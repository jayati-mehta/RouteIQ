"""Geospatial clustering, capacity routing and delivery duration prediction."""
from pathlib import Path
from functools import lru_cache
import math
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
ROOT=Path(__file__).parent
DEPOT=(43.59,-79.64)

def distance(a,b):
    lat1,lon1,lat2,lon2=map(math.radians,(*a,*b))
    h=math.sin((lat2-lat1)/2)**2+math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 6371*2*math.asin(math.sqrt(min(1,max(0,h))))

def length(route,points):
    coords=[DEPOT]+[points[i] for i in route]+[DEPOT]
    return sum(distance(a,b) for a,b in zip(coords,coords[1:]))

def improve(route,points):
    best=list(route)
    # Reverse consecutive stops when doing so shortens the entire trip
    changed=True
    while changed:
        changed=False
        current=length(best,points)
        for i in range(len(best)-1):
            for j in range(i+2,len(best)+1):
                trial=best[:i]+best[i:j][::-1]+best[j:]
                candidate=length(trial,points)
                if candidate+1e-8<current:
                    best,current,changed=trial,candidate,True
    return best

def plan(data,capacity=50):
    if capacity<1 or data.empty or data.id.duplicated().any() or not data.units.between(1,capacity).all():
        raise ValueError('Each unique order must fit inside vehicle capacity')
    points={r.id:(r.lat,r.lon) for r in data.itertuples()}
    sizes=dict(zip(data.id,data.units))
    baseline=[]
    for i in sorted(points):
        if not baseline or sum(sizes[x] for x in baseline[-1])+sizes[i]>capacity:
            baseline.append([])
        baseline[-1].append(i)
    remaining=set(points)
    routes=[]
    while remaining:
        route=[]
        load=0
        position=DEPOT
        while True:
            feasible=[i for i in remaining if sizes[i]+load<=capacity]
            if not feasible:
                break
            i=min(feasible,key=lambda i:(distance(position,points[i]),i))
            route.append(i)
            remaining.remove(i)
            load+=sizes[i]
            position=points[i]
        routes.append(improve(route,points))
    optimized_baseline=[improve(r,points) for r in baseline]
    # Keep the better solution instead of assuming the greedy heuristic always wins
    options=[routes,optimized_baseline]
    winner=min(options,key=lambda rr:(sum(length(r,points) for r in rr),len(rr)))
    def details(rr):
        return [{'stops':r,'units':int(sum(sizes[i] for i in r)),
                 'distance_km':float(length(r,points))} for r in rr]
    return {'baseline':details(baseline),'optimized':details(winner),
            'baseline_km':sum(length(r,points) for r in baseline),
            'optimized_km':sum(length(r,points) for r in winner)}

def clusters(data,k=3):
    # Approximate local east and north coordinates in kilometers
    xy=np.column_stack([(data.lon-DEPOT[1])*111.32*math.cos(math.radians(DEPOT[0])),
                        (data.lat-DEPOT[0])*110.57])
    return KMeans(n_clusters=k,n_init=10,random_state=42).fit_predict(xy)

@lru_cache(maxsize=1)
def train_eta():
    data=pd.read_csv(ROOT/'data/trips.csv')
    x=data[['distance_km','stops','rush']].copy()
    x['rush_distance']=x.distance_km*x.rush
    y=data.minutes
    split=int(len(x)*.8)
    model=LinearRegression().fit(x.iloc[:split],y.iloc[:split])
    pred=model.predict(x.iloc[split:])
    baseline=x.distance_km.iloc[split:]*2+x.stops.iloc[split:]*4
    return model,{'model_mae':float(mean_absolute_error(y.iloc[split:],pred)),
                  'model_rmse':float(root_mean_squared_error(y.iloc[split:],pred)),
                  'baseline_mae':float(mean_absolute_error(y.iloc[split:],baseline)),
                  'baseline_rmse':float(root_mean_squared_error(y.iloc[split:],baseline))}

def eta(km,stops,rush):
    m,_=train_eta()
    x=pd.DataFrame([[km,stops,int(rush),km*int(rush)]],columns=['distance_km','stops','rush','rush_distance'])
    return max(0,float(m.predict(x)[0]))
