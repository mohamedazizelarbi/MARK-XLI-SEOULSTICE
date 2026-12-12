"""Phase 05. Descriptive statistics on training years only."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pvlib.location import Location
from clean import TABLE, SITES, ZONES, REPORT, H

OUT = REPORT/"exploration"
COLORS = ["#075b79","#129a89","#b24d29","#e59622"]
SEASONS = ["DJF","MAM","JJA","SON"]


def training():
    d = pd.read_parquet(TABLE,filters=[("year","<=",2021)],
                        columns=["site","year","start_utc","ghi_w_m2","daylight","midpoint_deg"])
    if d.start_utc.max() >= pd.Timestamp("2022-01-01",tz="UTC"):
        raise ValueError("Training period exceeded")
    return d


def prepare(site,d):
    loc = Location(*SITES[site],tz=ZONES[site],altitude=0)
    d = d.set_index("start_utc").sort_index().copy()
    local = d.index.tz_convert(ZONES[site])
    d["date"] = local.strftime("%Y-%m-%d")
    d["hour"] = local.hour
    d["season"] = np.array(SEASONS)[local.month%12//3]
    d["change"] = d.ghi_w_m2.diff()
    # Integrate clear-sky estimates only on this training slice.
    estimates = []
    for _,part in d.groupby("year"):
        times = pd.date_range(part.index[0]+pd.Timedelta(seconds=150),periods=12*len(part),freq="5min")
        clear = loc.get_clearsky(times,model="ineichen").ghi.to_numpy()
        estimates.extend(clear.reshape(-1,12).mean(axis=1))
    d["clear"] = estimates
    ok = d.daylight & d.clear.ge(20)
    fraction = d.ghi_w_m2.div(d.clear.where(ok))
    d["variability"] = fraction.diff().abs()
    d["country"] = "Tunisia" if ZONES[site]=="Africa/Tunis" else "South Korea"
    if not d.index.to_series().diff().dropna().eq(H).all() or d.ghi_w_m2.isna().any():
        raise ValueError("Review gaps before differencing")
    return d.reset_index()


def export(d,name):
    d.to_csv(OUT/f"{name}.csv",index=False,float_format="%.8f")


def summarise(d):
    light = d[d.daylight]
    # The windows reflect the available archives. Exclude pairs crossing into 2021.
    pairs = light[light.variability.notna() &
                  light.start_utc.ne(pd.Timestamp("2021-01-01",tz="UTC"))].copy()
    pairs["window"] = np.where(pairs.year.eq(2021),"2021","2015-2020")
    windows = pairs.groupby(["country","window","season"]).variability.agg(
        pairs="size",mean="mean",median="median",p90=lambda x:x.quantile(.9)).reset_index()
    export(windows,"windows")
    print(windows.round(4).to_string(index=False))
    profile = d.groupby(["site","season","hour"]).ghi_w_m2.agg(["mean","size"]).reset_index()
    export(profile,"profiles")
    rows = []
    for kind in ["site","country"]:
        for key,group in light.groupby(kind):
            for season in ["All"]+SEASONS:
                part = group if season=="All" else group[group.season==season]
                for metric in ["ghi_w_m2","change","variability"]:
                    v = part[metric].dropna()
                    rows.append([key,season,metric,len(v),v.mean(),*v.quantile([.1,.5,.9]),v.abs().quantile(.9)])
    stats = pd.DataFrame(rows,columns=["area","season","metric","n","mean","p10","median","p90","abs_p90"])
    export(stats,"statistics")
    print(stats[(stats.season=="All") | ((stats.metric=="variability") &
          stats.area.isin(["Tunisia","South Korea"]))].round(4).to_string(index=False))
    daily = d.groupby(["site","date"]).agg(hours=("hour","size"),pairs=("variability","count"),
                                         score=("variability","mean")).reset_index()
    daily["candidate"] = daily.hours.eq(24) & daily.pairs.ge(6)
    export(daily,"daily_scores")
    examples=[]
    for site,group in daily[daily.candidate].groupby("site"):
        for q in [.1,.5,.9]:
            target=group.score.quantile(q)
            best=group.assign(distance=(group.score-target).abs()).sort_values(["distance","date"]).iloc[0]
            examples.append([site,q,best.date,best.score,best.pairs])
    ex=pd.DataFrame(examples,columns=["site","quantile","date","score","pairs"])
    export(ex,"examples")
    print(ex.to_string(index=False))
    return profile,light,ex


def canvas(title,caption,rows=2,cols=2):
    fig,axs=plt.subplots(rows,cols,figsize=(12,7.6))
    fig.subplots_adjust(left=.085,right=.96,top=.81,bottom=.15,wspace=.27,hspace=.48)
    fig.text(.055,.927,title,fontsize=21,weight="bold",color="#122e42")
    fig.text(.055,.875,"SEOULSTICE    /    NASA POWER    /    2015–2021 UTC training hours",fontsize=11,color="#477184")
    fig.text(.055,.035,caption,fontsize=11,color="#153b4e")
    for ax in axs.flat:
        ax.grid(axis="y",color="#dfebee")
        ax.set_axisbelow(True)
        ax.spines[["top","right","left"]].set_visible(False)
        ax.tick_params(length=0,pad=6,labelsize=9)
    return fig,axs.flat


def charts(d,profile,light,ex):
    fig,axes=canvas("Sunlight through the seasons",
        "Hourly averages include zeros. The largest summer midday values occur at the two Tunisian sites.")
    for ax,site in zip(axes,SITES):
        for season,color in zip(SEASONS,COLORS):
            p=profile[(profile.site==site)&(profile.season==season)]
            ax.plot(p.hour+.5,p["mean"],label=season,color=color,lw=2.3)
        ax.set(title=site,xlim=(0,24),xticks=range(0,25,4),ylim=(0,1000),ylabel="Mean GHI (W/m²)",xlabel="Local hour")
    fig.legend(*fig.axes[0].get_legend_handles_labels(),loc="upper right",bbox_to_anchor=(.97,.99),ncol=4,frameon=False)
    fig.savefig(OUT/"profiles.png",dpi=155)
    fig,axes=canvas("Daylight levels and hourly changes",
        "The two Korean sites have similar daylight distributions. Tozeur has the highest median GHI.",1,3)
    for ax,col,title,unit in zip(axes,["ghi_w_m2","change","variability"],
        ["Daylight GHI","Signed hourly change","Absolute change in GHI / clear sky"],
        ["W/m²","W/m²","Fraction of clear sky"]):
        for site,color in zip(SITES,COLORS):
            v=np.sort(light.loc[light.site==site,col].dropna())
            ax.step(v,np.arange(1,len(v)+1)/len(v)*100,where="post",label=site,color=color,lw=2)
        ax.set(title=title,xlabel=unit,ylim=(0,101))
    fig.axes[0].set_ylabel("Cumulative share (%)")
    fig.axes[0].legend(frameon=False,loc="lower right")
    fig.savefig(OUT/"distributions.png",dpi=155)
    fig,axes=canvas("Days with low, typical and high variability",
        "Dates follow each city’s local clock. Variability measures changes relative to clear sky, so a dim day can also be stable.")
    for ax,site in zip(axes,SITES):
        for row,color in zip(ex[ex.site==site].itertuples(),[COLORS[0],COLORS[1],COLORS[2]]):
            g=d[(d.site==site)&(d.date==row.date)]
            ax.plot(g.hour+.5,g.ghi_w_m2,label=f"P{int(row.quantile*100)}  {row.date}",color=color,lw=2)
        ax.set(title=site,xlim=(0,24),xticks=range(0,25,4),ylim=(0,1100),ylabel="GHI (W/m²)",xlabel="Local hour")
        ax.legend(fontsize=8,frameon=False,loc="upper left")
    fig.savefig(OUT/"examples.png",dpi=155)
    plt.close("all")


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    data=training()
    frame=pd.concat([prepare(site,data[data.site==site]) for site in SITES],ignore_index=True)
    charts(frame,*summarise(frame))
