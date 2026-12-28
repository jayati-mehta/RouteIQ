"""Render the actual baseline and optimized geographic route plans."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from pathlib import Path
from model import plan,DEPOT,ROOT
import math

def main():
    data=pd.read_csv(ROOT/'data/orders.csv')
    p=plan(data)
    points={r.id:(r.lat,r.lon) for r in data.itertuples()}
    fig,axes=plt.subplots(1,2,figsize=(12,5),sharey=True,sharex=True)
    for key,ax in zip(['baseline','optimized'],axes):
        for r in p[key]:
            coords=[DEPOT]+[points[i] for i in r['stops']]+[DEPOT]
            ax.plot([c[1] for c in coords],[c[0] for c in coords],marker='o',ms=3,lw=1.3,alpha=.8)
        ax.scatter([DEPOT[1]],[DEPOT[0]],marker='s',s=80,color='#132b32',zorder=10)
        ax.set_title(f'{key.title()} | {p[key+"_km"]:.1f} km',loc='left',fontweight='bold')
        ax.set_xlabel('Longitude')
        ax.set_aspect(1/math.cos(math.radians(DEPOT[0])))
        ax.grid(alpha=.2)
    axes[0].set_ylabel('Latitude')
    fig.suptitle('RouteIQ | Simulated delivery paths and depot',fontweight='bold')
    fig.tight_layout()
    fig.savefig(Path(__file__).parent/'docs/routes.svg')
if __name__=='__main__':
    main()
