"""Funciones transparentes de vigilancia. Uso docente; no declara brotes."""
from collections import defaultdict
from datetime import date, datetime, timedelta
import math, statistics

T95={5:2.776445105,6:2.570581836,7:2.446911849,8:2.364624252,9:2.306004135,10:2.262157163}

def integer(value, label, minimum=0, maximum=None):
    if value is None or isinstance(value,bool): raise ValueError(f'{label}: falta un entero.')
    try: number=float(value)
    except (TypeError,ValueError): raise ValueError(f'{label}: valor no numérico.')
    if not math.isfinite(number) or not number.is_integer() or number<minimum or (maximum is not None and number>maximum):
        raise ValueError(f'{label}: valor fuera del dominio.')
    return int(number)

def validate_weekly(records):
    clean=[]; seen=set()
    required={'evento','territorio','ano','semana','casos','completa'}
    for i,r in enumerate(records,2):
        if not required.issubset(r): raise ValueError('Columnas requeridas: '+', '.join(sorted(required)))
        e=str(r['evento'] or '').strip(); t=str(r['territorio'] or '').strip()
        if not e or not t: raise ValueError(f'Fila {i}: evento o territorio vacío.')
        y=integer(r['ano'],f'Fila {i}, año',1900,2200); w=integer(r['semana'],f'Fila {i}, semana',1,53)
        n=integer(r['casos'],f'Fila {i}, casos'); c=integer(r['completa'],f'Fila {i}, completa',0,1)
        key=(e,t,y,w)
        if key in seen: raise ValueError(f'Fila {i}: clave semanal duplicada; revisar origen, no sumar automáticamente.')
        seen.add(key); clean.append(dict(evento=e,territorio=t,ano=y,semana=w,casos=n,completa=c))
    if not clean: raise ValueError('No hay filas de datos.')
    return clean

def log_channel(values):
    """Adaptación a conteos: log(casos+1), t IC95% media, exp()-1.
    No es intervalo de predicción ni reproduce el cálculo original sobre tasas.
    """
    n=len(values)
    if n not in T95: raise ValueError('Se requieren entre 5 y 10 años completos.')
    z=[math.log1p(integer(v,'Casos')) for v in values]
    mu=statistics.mean(z); margin=T95[n]*statistics.stdev(z)/math.sqrt(n)
    return (max(0,math.expm1(mu-margin)),math.expm1(mu),max(0,math.expm1(mu+margin)))

def analyze_weekly(records,target_year=None,baseline_years=None):
    rows=validate_weekly(records)
    target_year=integer(target_year or max(r['ano'] for r in rows),'Año objetivo',1900,2200)
    years=list(baseline_years or range(target_year-5,target_year))
    if len(set(years))!=len(years) or len(years) not in T95 or any(y>=target_year for y in years):
        raise ValueError('Referencia: 5 a 10 años distintos, anteriores al objetivo.')
    lookup={(r['evento'],r['territorio'],r['ano'],r['semana']):r for r in rows}
    results=[]
    for r in rows:
        if r['ano']!=target_year: continue
        e,t,w=r['evento'],r['territorio'],r['semana']
        out=dict(r,li=None,esperado=None,ls=None,razon_oe=None,estado='no_evaluable',motivo='',mmwr_observado=None,mmwr_esperado=None,mmwr_umbral=None,mmwr_razon=None)
        hist=[lookup.get((e,t,y,w)) for y in years]
        if not r['completa']: out['motivo']='Semana actual incompleta: no se emite señal.'
        elif any(h is None or not h['completa'] for h in hist): out['motivo']='Historia incompleta para esta semana; ausencia no equivale a cero.'
        else:
            li,ex,ls=log_channel([h['casos'] for h in hist])
            out.update(li=li,esperado=ex,ls=ls,razon_oe=r['casos']/ex if ex>0 else None)
            out['estado']='sobre_limite' if r['casos']>ls else ('sobre_media' if r['casos']>ex else 'en_rango')
            out['motivo']='Revisar señal con el equipo; no confirma brote.' if r['casos']>ls else 'Interpretar con calidad, retrasos y contexto.'
            if ex==0: out['motivo']+=' Esperado cero: razón O/E indefinida.'
        # MMWR: los 3 bloques adyacentes de 4 semanas de cada uno de 5 años.
        # Bordes del calendario: no se envuelven ni imputan semanas automáticamente.
        if len(years)==5 and w>=8 and w<=49 and r['completa']:
            current=[lookup.get((e,t,target_year,k)) for k in range(w-3,w+1)]
            windows=[]; ok=all(a and a['completa'] for a in current)
            for y in years:
                for delta in (-4,0,4):
                    block=[lookup.get((e,t,y,k)) for k in range(w+delta-3,w+delta+1)]
                    if not all(a and a['completa'] for a in block): ok=False
                    else: windows.append(sum(a['casos'] for a in block))
            if ok and len(windows)==15:
                ob=sum(a['casos'] for a in current); ex=statistics.mean(windows)
                out.update(mmwr_observado=ob,mmwr_esperado=ex,mmwr_umbral=ex+2*statistics.stdev(windows),mmwr_razon=ob/ex if ex else None)
        results.append(out)
    if not results: raise ValueError('El año objetivo no tiene datos.')
    return dict(target_year=target_year,baseline_years=years,method='Adaptación docente log(casos+1), IC95% de la media con t; MMWR de 4 semanas',rows=sorted(results,key=lambda r:(r['evento'],r['territorio'],r['semana'])))

def parse_date(value):
    if value in (None,''): return None
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    try:return date.fromisoformat(str(value).strip()[:10])
    except ValueError:raise ValueError('Fecha inválida: use AAAA-MM-DD.')

def sample_status(onset,sample,kind):
    if kind not in ('suero','respiratoria','orina'):raise ValueError('Tipo de muestra no reconocido.')
    a,b=parse_date(onset),parse_date(sample)
    if not a or not b:return {'dias':None,'estado':'sin_dato'}
    days=(b-a).days
    if days<0:return {'dias':days,'estado':'revisar_fecha_preexantema'}
    limit={'suero':30,'respiratoria':14,'orina':10}[kind]
    if days>limit: status='fuera_ventana_revisar'
    elif kind!='suero' and days>7:status='ventana_ampliada_revisar'
    else:status='en_ventana_temporal'
    return {'dias':days,'estado':status}

def sarampion(cases,contacts):
    ids=set(); output=[]; byid={}; alerts=[]
    for c in cases:
        identifier=str(c.get('id_caso','')).strip()
        if not identifier or identifier in ids:raise ValueError('id_caso vacío o duplicado.')
        ids.add(identifier); onset=parse_date(c.get('exantema')); byid[identifier]=onset
        o={'id_caso':identifier,'exantema':onset.isoformat() if onset else None,
           'exposicion_desde':(onset-timedelta(days=21)).isoformat() if onset else None,
           'exposicion_hasta':(onset-timedelta(days=7)).isoformat() if onset else None,
           'transmisible_desde':(onset-timedelta(days=4)).isoformat() if onset else None,
           'transmisible_hasta':(onset+timedelta(days=4)).isoformat() if onset else None}
        for kind in ('suero','respiratoria','orina'):o[kind]=sample_status(onset,c.get(kind),kind)
        for field,start,end in [('transporte_dias','suero','recepcion'),('laboratorio_dias','recepcion','resultado')]:
            a,b=parse_date(c.get(start)),parse_date(c.get(end))
            o[field]=(b-a).days if a and b else None
            o[field+'_estado']='sin_dato' if not(a and b) else ('revisar_orden' if b<a else 'intervalo_calculado')
        a,b=c.get('notificacion'),c.get('investigacion')
        o['investigacion_horas']=None; o['investigacion_estado']='sin_dato'
        if a and b:
            try:
                da=datetime.fromisoformat(str(a)); db=datetime.fromisoformat(str(b))
                if 'T' not in str(a) or 'T' not in str(b):o['investigacion_estado']='requiere_hora'
                elif da.utcoffset() is None or db.utcoffset() is None:o['investigacion_estado']='requiere_zona_horaria'
                else:
                    h=(db-da).total_seconds()/3600; o['investigacion_horas']=h
                    o['investigacion_estado']='revisar_orden' if h<0 else ('menor_48h' if h<48 else '48h_o_mas_revisar')
            except (ValueError,TypeError):o['investigacion_estado']='revisar_formato_o_zona'
        # Convención del protocolo v06, desde exantema del índice, no alta automática.
        o['fin_seguimiento_referencia']=(onset+timedelta(days=30)).isoformat() if onset else None
        output.append(o)
    edges=[]
    for c in contacts:
        source=str(c.get('fuente','')); target=str(c.get('contacto','')); when=parse_date(c.get('fecha_contacto'))
        if source not in ids or target not in ids or source==target:raise ValueError('Contacto con ID no válido o autorreferencia.')
        a,b=byid[source],byid[target]
        compatible=bool(a and b and when and a-timedelta(days=4)<=when<=a+timedelta(days=4) and 7<=(b-when).days<=21)
        state='hipotesis_compatible' if compatible else ('sin_dato' if not(a and b and when) else 'incompatible_revisar')
        edges.append(dict(fuente=source,contacto=target,fecha_contacto=when.isoformat() if when else None,estado=state,
            seguimiento_exposicion_referencia=(when+timedelta(days=30)).isoformat() if when else None,
            regla_seguimiento='Circular 000004/2026, 2.2.10: 30 días desde exposición a confirmado en transporte/espacio cerrado. Verificar aplicabilidad. No es alta automática.'))
    n=len(output); valid=sum(o['suero']['estado']=='en_ventana_temporal' for o in output)
    return {'cases':output,'edges':edges,'suero_numerador':valid,'suero_denominador':n,'suero_porcentaje':100*valid/n if n else None,
        'nota':'La oportunidad temporal no prueba calidad de muestra, infección ni fuente de transmisión. Revisión por referente y laboratorio.'}
