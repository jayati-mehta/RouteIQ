from pathlib import Path
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from model import DEPOT,plan,clusters,eta,train_eta

app=FastAPI(title='RouteIQ',version='1.0')
ROOT=Path(__file__).parent

@app.get('/health')
def health():
    return {'status':'ok'}

@app.get('/metrics')
def metrics():
    return train_eta()[1]

@app.get('/plan')
def route_plan(capacity:int=Query(50,ge=10,le=150),rush:bool=False,cost_per_km:float=Query(.7,ge=0,le=20)):
    data=pd.read_csv(ROOT/'data/orders.csv')
    data['cluster']=clusters(data)
    result=plan(data,capacity)
    for group in ['baseline','optimized']:
        for route in result[group]:
            route['eta_minutes']=eta(route['distance_km'],len(route['stops']),rush)
            route['distance_cost']=route['distance_km']*cost_per_km
    return {**result,'orders':data.to_dict('records'),'depot':DEPOT,'capacity':capacity,
            'cost_per_km':cost_per_km,'rush':rush}

@app.get('/',response_class=HTMLResponse)
def dashboard():
    return (ROOT/'dashboard.html').read_text(encoding='utf-8')
