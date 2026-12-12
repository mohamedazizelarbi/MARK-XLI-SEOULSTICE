"""Descriptive uncertainty for fixed 2022 forecasts only. No model selection."""
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1]/"reports/comparison"
PAIRS = [("B","C"), ("B","D"), ("D","C"), ("A","C"), ("A","D")]


def draw_days(block, n=365):
    rng = np.random.default_rng(42)
    starts = rng.integers(0,n-block+1,size=(2000,(n+block-1)//block))
    return (starts[:,:,None]+np.arange(block)).reshape(2000,-1)[:,:n]


def main():
    v = pd.read_csv(OUT/"validation.csv",parse_dates=["target_utc"])
    if (not v.target_utc.dt.year.eq(2022).all() or v.duplicated(["site","target_utc"]).any()
            or len(v)!=16262):
        raise ValueError("Expected paired 2022 keys only")
    scores = pd.read_csv(OUT/"scores.csv").set_index(["area","model"])
    rows = []
    for country,sites in {"Tunisia":["Tunis","Tozeur"],"South Korea":["Seoul","Daegu"]}.items():
        for block in (7,14):
            days = draw_days(block)
            results = []
            for site in sites:
                p = v[v.site==site]
                losses = p[list("ABCD")].sub(p.observed,axis=0).abs()
                groups = losses.groupby(p.target_utc.dt.day_of_year)
                if groups.ngroups!=365 or not np.isfinite(losses.values).all():
                    raise ValueError("Missing day or prediction")
                sums = groups.sum().to_numpy()
                counts = groups.size().to_numpy()
                results.append(sums[days].sum(axis=1)/counts[days].sum(axis=1)[:,None])
                np.testing.assert_allclose(losses.mean(),[scores.loc[(site,m),"mae"] for m in "ABCD"])
            draws = pd.DataFrame(np.mean(results,axis=0),columns=list("ABCD"))
            for base,model in PAIRS:
                # Retain the protocol sign: positive values favour the candidate.
                ref = scores.loc[(country,base),"mae"]
                gain = ref-scores.loc[(country,model),"mae"]
                low,high = np.quantile(draws[base]-draws[model],[.025,.975])
                rows.append([country,block,base,model,gain,100*gain/ref,low,high])
    table = pd.DataFrame(rows,columns=["country","block_days","reference","candidate",
                                       "gain_w_m2","gain_percent","lower_w_m2","upper_w_m2"])
    table.to_csv(OUT/"validation_margins.csv",index=False)
    print(table.round(4).to_string(index=False))


if __name__=="__main__":
    main()
