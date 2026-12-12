"""Phase 06. No future GHI or observed weather is used to make predictions."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pvlib.location import Location

from clean import H, REPORT, TABLE, SITES, ZONES, history_valid
from example_cloud import CACHE, OUT, EXAMPLES

START = pd.Timestamp("2022-01-01", tz="UTC")
END = pd.Timestamp("2023-01-01", tz="UTC")
COUNTRIES = {"Tunisia": ["Tunis","Tozeur"], "South Korea": ["Seoul","Daegu"]}


def clear_sky(site, idx):
    loc = Location(*SITES[site], tz=ZONES[site], altitude=0)
    grid = pd.date_range(idx[0]+pd.Timedelta(seconds=150), periods=12*len(idx), freq="5min")
    estimates = loc.get_clearsky(grid, model="ineichen").ghi.to_numpy()
    if not np.isfinite(estimates).all() or (estimates < 0).any():
        raise ValueError("Invalid clear-sky calculation")
    return pd.Series(estimates.reshape(-1,12).mean(axis=1), index=idx)


def predict(ghi, sky):
    if not ghi.index.equals(sky.index):
        raise ValueError("Mismatched series")
    ok = history_valid(ghi)
    last, previous = ghi.shift(), sky.shift()
    fallback = previous.lt(20)
    ordinary = last.where(ok)
    smart = ordinary * sky / previous.where(~fallback)
    return pd.DataFrame({"previous_clear": previous, "target_clear": sky,
                         "fallback": fallback, "A0": ordinary,
                         "A": smart.where(~fallback,ordinary)})


def window(site, start, end):
    if end > END:
        raise ValueError("Held-out target")
    index = pd.date_range(start-3*H,end,inclusive="left",freq="h")
    cols = ["start_utc","ghi_w_m2","eligible","midpoint_deg"]
    d = pd.read_parquet(TABLE, columns=cols, filters=[
        ("site","=",site),("year","<=",2022),("start_utc",">=",index[0]),
        ("start_utc","<",end)]).set_index("start_utc")
    if not d.index.is_unique:
        raise ValueError("Duplicate source hour")
    d = d.reindex(index)
    out = predict(d.ghi_w_m2,clear_sky(site,index))
    out["observed"] = d.ghi_w_m2
    out["eligible"] = d.midpoint_deg.gt(5) & d.ghi_w_m2.notna() & history_valid(d.ghi_w_m2)
    if not out.eligible.iloc[3:].eq(d.eligible.iloc[3:]).all():
        raise ValueError("Eligibility differs from Phase 04")
    out["site"] = site
    out["midpoint_deg"] = d.midpoint_deg
    out = out.iloc[3:].rename_axis("target_utc")
    if not np.isfinite(out[["A0","A"]]).all().all():
        raise ValueError("Check gaps before scoring")
    return out


def metrics(v):
    if v.duplicated(["site","target_utc"]).any() or not v.eligible.all():
        raise ValueError("Invalid validation keys")
    rows = {}
    for site,d in v.groupby("site"):
        result = {"hours":len(d),"fallback_hours":int(d.fallback.sum())}
        for run in ("A0","A"):
            errors = d[run]-d.observed
            result[run+"_mae"] = errors.abs().mean()
            result[run+"_rmse"] = np.sqrt((errors**2).mean())
        rows[site] = result
    scores = pd.DataFrame.from_dict(rows,orient="index")
    for country,sites in COUNTRIES.items():
        summary = scores.loc[sites].mean()
        for col in ("hours","fallback_hours"):
            summary[col] = scores.loc[sites,col].sum()
        scores.loc[country] = summary
    scores["reduction_pct"] = 100*(1-scores.A_mae/scores.A0_mae)
    return scores.astype({"hours":int,"fallback_hours":int}).rename_axis("area")


def examples():
    selected = pd.read_csv(EXAMPLES)
    groups = []
    for row in selected.itertuples():
        site = row.site
        start = pd.Timestamp(row.date,tz=ZONES[site]).tz_convert("UTC")
        d = window(site,start,start+24*H)
        cloud = json.loads((CACHE/f"{site}-{row.date}.json").read_bytes())["properties"]["parameter"]["CLOUD_AMT"]
        d["cloud_pct"] = [cloud[k] for k in d.index.strftime("%Y%m%d%H")]
        d["partial_cloud"] = d.cloud_pct.between(25,75) & d.eligible
        d["local_day"],d["hour"] = row.date,range(24)
        d["percentile"] = round(100*row.quantile)
        lit = d.index[d.target_clear.gt(0)]
        d["edge"] = np.select([d.index==lit[0],d.index==lit[-1]],["rise","set"],default="")
        groups.append(d.reset_index())
    return pd.concat(groups,ignore_index=True)


def chart(d):
    fig,axes = plt.subplots(4,3,figsize=(14,12),sharex=True,sharey=True)
    fig.subplots_adjust(left=.08,right=.98,top=.84,bottom=.09,hspace=.48,wspace=.12)
    fig.text(.055,.95,"Next-hour forecasts on twelve training days",fontsize=23,weight="bold",color="#163249")
    fig.text(.055,.914,"SEOULSTICE    /    NASA POWER    /    Local time    /    Days selected by variability within each city",color="#36596a",fontsize=12)
    for i,site in enumerate(SITES):
        for j,q in enumerate((10,50,90)):
            p = d[(d.site==site)&(d.percentile==q)]
            ax = axes[i,j]
            for h in p.loc[p.partial_cloud,"hour"]:
                ax.axvspan(h,h+1,color="#fae6b5",lw=0)
            for h in p.loc[p.edge.ne(""),"hour"]:
                ax.axvspan(h,h+1,color="#dfe8f1",lw=0)
            for col,color,style,label in [("observed","#122a40","-","NASA GHI"),
                     ("A0","#c45424","--","Ordinary"),("A","#007d76","-.","Smart")]:
                ax.plot(p.hour+.5,p[col],style,color=color,lw=2.1,label=label)
            ax.set(title=f"{site}   ·   {p.local_day.iloc[0]}   ·   P{q}",xlim=(0,24),
                   xticks=[0,6,12,18,24],ylim=(-20, max(1100,d[["observed","A0","A"]].max().max()*1.04)))
            if j==0:
                ax.set_ylabel("GHI (W/m²)")
            if i==3:
                ax.set_xlabel("Local hour")
            ax.spines[["right","top","left"]].set_visible(False)
            ax.grid(axis="y",alpha=.25)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="upper left",bbox_to_anchor=(.05,.905),frameon=False,ncol=3)
    fig.text(.47,.879,"Blue bands mark daylight edges. Gold marks 25–75% cloud cover on eligible hours.",fontsize=10)
    fig.text(.055,.022,"Ordinary persistence trails changes in sunlight. Smart persistence adjusts for the Sun’s path but can miss abrupt changes.",fontsize=12)
    fig.savefig(OUT/"examples.png",dpi=145)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    data = pd.concat([window(s,START,END).reset_index() for s in SITES],ignore_index=True)
    valid = data[data.eligible].copy()
    scores = metrics(valid)
    coverage = pd.read_csv(REPORT/"coverage.csv").query("year==2022").set_index("site")
    if not scores.loc[coverage.index,"hours"].eq(coverage.eligible).all():
        raise ValueError("Coverage mismatch")
    valid.to_csv(OUT/"validation.csv",index=False)
    scores.to_csv(OUT/"scores.csv")
    print(scores.to_string())
    ex = examples()
    ex.to_csv(OUT/"examples.csv",index=False)
    chart(ex)
    print("Edge windows and fallback counts")
    print(ex.groupby("edge").fallback.agg(["sum","size"]))
    print("Eligible partial cloud hours",ex.partial_cloud.sum())


if __name__=="__main__":
    main()
