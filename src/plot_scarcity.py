"""Paired change in MAE for every local training window."""
import calendar
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path

folder=Path(__file__).resolve().parents[1]/"reports/scarcity"
data=pd.read_csv(folder/"windows.csv",parse_dates=["start"])
fig,axs=plt.subplots(2,2,figsize=(13,8.5))
fig.subplots_adjust(left=.08,bottom=.14,top=.77,right=.96,hspace=.52,wspace=.18)
ink="#142f45"
fig.text(.06,.928,"When does adding Korean history help?",fontsize=23,color=ink,weight="bold")
fig.text(.06,.873,"Tunis and Tozeur  /  2022 validation  /  Reduction in mean absolute error versus local training alone (W/m²)",fontsize=12,color=ink)
for ax,m in zip(axs.flat,[1,3,6,12]):
    section=data[data.months==m]
    for j,(model,label,color) in enumerate([("pooled","Pooled training","#006d78"),
                                             ("transfer","Korean pretraining","#bd501d"),
                                             ("balanced","Equal country weights","#5963a9")]):
        d=section[section.model==model]
        x=np.arange(len(d))
        ax.bar(x+(j-1)*.25,d.gain,width=.23,color=color,label=label)
    ax.set_xticks(x,[calendar.month_abbr[a] for a in d.start.dt.month])
    ax.set_title(f"{m} month"+("s" if m>1 else "")+" of Tunisian training data",loc="left",fontsize=14,color=ink,weight="bold")
    ax.axhline(0,color=ink,lw=1)
    ax.grid(axis="y",color="#dee6eb")
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=6,labelsize=10,colors=ink)
    ax.set_xlim(-.55,len(d)-.45)
    ax.set_xlabel("First month of training in 2021",color=ink)
fig.legend(*axs[0,0].get_legend_handles_labels(),ncol=3,frameon=False,loc="upper left",bbox_to_anchor=(.055,.856),fontsize=11)
fig.text(.06,.046,"Above zero favours adding Korean data. Each panel uses a different vertical scale. All windows share the same 8,128 validation hours.",color=ink,fontsize=10.5)
fig.savefig(folder/"windows.png",dpi=150)
plt.close(fig)
