"""Todos los registros generados son ficticios y reproducibles."""
import math,random,json
from datetime import date,timedelta
from pathlib import Path
from .io_utils import write_xlsx,write_csv

def generate(base):
    base=Path(base);base.mkdir(parents=True,exist_ok=True);rng=random.Random(20261112);weekly=[];climate=[]
    for year in range(2016,2026):
        for week in range(1,53):
            rain=max(0,100+70*math.sin(2*math.pi*(week-8)/52)+rng.gauss(0,18))
            temp=26+2*math.sin(2*math.pi*week/52)+rng.gauss(0,.4)
            for event,scale in [('Dengue',28),('IRA',110),('TB',9)]:
                for territory,mult in [('Territorio_A',1),('Territorio_B',.62)]:
                    season=1+.45*math.sin(2*math.pi*(week-12)/52)
                    bump=1.9 if year==2025 and 30<=week<=38 and event=='Dengue' else 1
                    value=max(0,round(scale*mult*season*bump*(1+.02*(year-2016))+rng.gauss(0,scale*.12)))
                    weekly.append(dict(evento=event,territorio=territory,ano=year,semana=week,casos=value,completa=0 if year==2025 and week==52 else 1))
                    if event=='Dengue' and territory=='Territorio_A':climate.append(dict(ano=year,semana=week,casos=value,lluvia_mm=round(rain,2),temperatura_c=round(temp,2)))
    write_xlsx(base/'semanal_sintetica.xlsx',{'semanal':weekly});write_csv(base/'clima_sintetico.csv',climate)
    specs=[('C01','2026-10-01',2,3,4),('C02','2026-10-14',0,7,7),('C03','2026-10-17',30,14,10),('C04','2026-10-28',31,15,11),('C05','2026-11-01',None,None,None),('C06','2026-11-02',-1,2,3)]
    cases=[]
    for i,(cid,d,a,b,c) in enumerate(specs):
        onset=date.fromisoformat(d)
        def after(n):return (onset+timedelta(days=n)).isoformat() if n is not None else None
        cases.append(dict(id_caso=cid,exantema=d,suero=after(a),respiratoria=after(b),orina=after(c),notificacion=d+'T09:00:00-05:00',investigacion=after(1 if i<3 else 3)+'T10:00:00-05:00',recepcion=after(a+2) if a is not None else None,resultado=after(a+5) if a is not None else None))
    contacts=[dict(fuente='C01',contacto='C02',fecha_contacto='2026-10-03'),dict(fuente='C01',contacto='C03',fecha_contacto='2026-10-04'),dict(fuente='C02',contacto='C04',fecha_contacto='2026-10-16'),dict(fuente='C01',contacto='C06',fecha_contacto='2026-10-04')]
    write_xlsx(base/'sarampion_sintetico.xlsx',{'casos':cases,'contactos':contacts})
    snapshot={'evento':'ETA — simulación docente','lugar':'Territorio ficticio A','deteccion':'2026-10-01T09:00:00-05:00','corte':'2026-10-02T09:00:00-05:00','casos':18,'expuestos':60,'hospitalizados':3,'fallecidos':0,'muestras_tomadas':8,'resultados_disponibles':0,'hipotesis':'Exposición alimentaria compartida; agente no confirmado.','acciones':['Verificar definición operativa de caso.','Completar entrevistas de exposición y coordinación con laboratorio.'],'pendientes':['Resultados de laboratorio.','Listado depurado y denominador final.'],'fuente':'Escenario sintético del curso; ninguna persona real.','responsable':'Equipo docente','aprobado':False}
    (base/'brote_24h.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2),encoding='utf-8')
    snapshot.update(corte='2026-10-04T09:00:00-05:00',casos=24,hospitalizados=4,resultados_disponibles=5,hipotesis='Exposición común aún en investigación; resultados requieren interpretación del laboratorio.')
    (base/'brote_72h.json').write_text(json.dumps(snapshot,ensure_ascii=False,indent=2),encoding='utf-8')
    return weekly,cases,contacts
