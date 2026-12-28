"""Produce fictional Mississauga area delivery demand and trip observations."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).parent

def orders(n=60,seed=42):
    rng=np.random.default_rng(seed)
    centers=np.array([[43.59,-79.64],[43.64,-79.69],[43.55,-79.58]])
    points=centers[rng.integers(0,3,n)]+rng.normal(0,.012,(n,2))
    return pd.DataFrame({'id':[f'D{i:03}' for i in range(n)],'lat':points[:,0].round(5),
                         'lon':points[:,1].round(5),'units':rng.integers(1,11,n)})

def trips(n=1600,seed=91):
    rng=np.random.default_rng(seed)
    distance=rng.uniform(5,100,n)
    stops=rng.integers(2,25,n)
    rush=rng.integers(0,2,n)
    minutes=np.maximum(10,distance*(1.65+.7*rush)+stops*4+rng.normal(0,8,n))
    return pd.DataFrame(dict(distance_km=distance.round(2),stops=stops,rush=rush,minutes=minutes.round(2)))

if __name__=='__main__':
    orders().to_csv(ROOT/'data/orders.csv',index=False)
    trips().to_csv(ROOT/'data/trips.csv',index=False)
