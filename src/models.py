"""Comparación temporal reproducible: persistencia vs ridge sobre log(conteos+1).
Datos sintéticos: los resultados NO prueban capacidad para pronosticar dengue real.
"""
import math,json
from pathlib import Path
import numpy as np
from .io_utils import read_table,write_csv

def benchmark(path,output):
    data=read_table(path);data=sorted(data,key=lambda r:(int(r['ano']),int(r['semana'])))
    X=[];y=[];dates=[];naive=[]
    for i in range(4,len(data)-1):
        # Pronóstico emitido al cierre de t para t+1. Solo información <=t.
        r=data[i]; target=data[i+1]
        X.append([math.log1p(float(r['casos'])),math.log1p(float(data[i-1]['casos'])),math.log1p(float(data[i-3]['casos'])),float(data[i-3]['lluvia_mm']),float(data[i-1]['temperatura_c']),math.sin(2*math.pi*int(target['semana'])/52),math.cos(2*math.pi*int(target['semana'])/52)])
        y.append(float(target['casos']));naive.append(float(r['casos']));dates.append((int(target['ano']),int(target['semana'])))
    X=np.array(X);y=np.array(y);naive=np.array(naive);years=np.array([d[0] for d in dates])
    train=years<=2022;cal=years==2023;test=years>=2024
    if not train.any() or not cal.any() or not test.any():raise ValueError('Se necesitan entrenamiento <=2022, calibración 2023, prueba >=2024.')
    mu=X[train].mean(axis=0);sd=X[train].std(axis=0);sd[sd==0]=1
    z=np.column_stack([np.ones(len(X)),(X-mu)/sd]);penalty=np.eye(z.shape[1]);penalty[0,0]=0
    beta=np.linalg.solve(z[train].T@z[train]+10*penalty,z[train].T@np.log1p(y[train]))
    pred=np.maximum(0,np.expm1(z@beta));q=float(np.quantile(np.abs(y[cal]-pred[cal]),.9,method='higher'))
    rows=[]
    for i in np.flatnonzero(test):rows.append(dict(ano=dates[i][0],semana=dates[i][1],observado=float(y[i]),persistencia=float(naive[i]),ridge=float(pred[i]),inferior=max(0,float(pred[i]-q)),superior=float(pred[i]+q)))
    metrics={'horizonte':'1 semana; información disponible hasta t','entrenamiento':'2016–2022','calibracion':'2023','prueba':'2024–2025','MAE_persistencia':float(np.mean(np.abs(y[test]-naive[test]))),'MAE_ridge':float(np.mean(np.abs(y[test]-pred[test]))),'cobertura_banda_empirica':float(np.mean(np.abs(y[test]-pred[test])<=q)),'radio_banda':q,'nota':'Banda empírica del percentil 90 de errores de calibración; no garantiza cobertura con dependencia o deriva. Datos sintéticos. Hiperparámetro ridge=10 fijado antes de prueba. No optimizado en test.'}
    out=Path(output);out.mkdir(parents=True,exist_ok=True);write_csv(out/'pronostico_sintetico.csv',rows)
    (out/'metricas_modelo.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8');return metrics,rows
