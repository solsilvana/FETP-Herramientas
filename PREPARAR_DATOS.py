from pathlib import Path
import sys,json,hashlib,csv,math
from lxml import etree as E
LAB=Path(__file__).resolve().parent
ROOT=LAB
sys.path.insert(0,str(LAB))
from src.tosferina_importer import merge_case_files,read_population
import argparse
ap=argparse.ArgumentParser(description='Reconstruir los agregados docentes y el mapa local.');ap.add_argument('--source',required=True);args=ap.parse_args();SOURCE=Path(args.source)
data=merge_case_files(sorted((SOURCE/'DatosTosferina/Casos').glob('*.xlsx')))
print('Procesando PPED DANE...',flush=True)
pop=read_population(next((SOURCE/'DatosTosferina/Poblacion').glob('*.xlsx')),data['years'])
data['population']=pop['population'];data['names']={**data['names'],**pop['names']};data['population_audit']=pop['audit']
data['meta']={'event':800,'geography':'Procedencia/ocurrencia: COD_PAIS_O=170 y COD_DPTO_O + COD_MUN_O','time':'Año y semana de notificación (ANO + SEMANA)','classification':'Estado_final_de_caso 3/4/5; si falta, nombre final o AJUSTE','source':'Sivigila: archivos aportados por Silvana, 2019–2025. Población DANE PPED, actualización 30/07/2025.','protocol':'INS. Protocolo de tos ferina, versión 05, 05/07/2024, pp. 21–23.','protocol_url':'https://www.ins.gov.co/buscador-eventos/Lineamientos/Pro_Tos%20ferina%202024.pdf','reference_report':'TOSFERINA PE X 2026.pdf, pp. 1–5 (referencia de diseño e indicadores, no fuente de los conteos 2019–2025).','date':'2026-11-13','limitations':['Extractos de confirmados: no contienen el universo de notificados/probables/descartados.','CON_FIN=2 no acredita atribución causal ni unidad de análisis de la muerte.','Semanas sin casos equivalen a cero registros del extracto, no certifican notificación negativa.','Faltan IEC, muestras, vacunación y unidad de análisis para sus indicadores de proceso.']}
data['validation']={'unmatched_population':sorted(set(c['geo'] for c in data['cells'])-set(p['geo'] for p in data['population'])),'counts_by_year':{y:sum(c['n'] for c in data['cells'] if c['year']==y) for y in data['years']}}
dest=LAB/'data/processed';dest.mkdir(exist_ok=True)
(dest/'tosferina_agregado.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(dest/'tosferina_data.js').write_text('window.TOSFERINA_DATA='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
with (dest/'tosferina_semanal_municipal.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(data['cells'][0]));w.writeheader();w.writerows(data['cells'])
print('Datos:',json.dumps({'years':data['years'],'cells':len(data['cells']),'population_rows':len(data['population']),'validation':data['validation'],'population_audit':pop['audit']},ensure_ascii=False),flush=True)

def simplify(points,tol=.0008):
    if len(points)<8:return points
    # Douglas–Peucker. Conserva cada polígono y cada anillo, incluso islas pequeñas.
    keep={0,len(points)-1};stack=[(0,len(points)-1)];tol2=tol*tol
    while stack:
        first,last=stack.pop();ax,ay=points[first];bx,by=points[last];dx,dy=bx-ax,by-ay;den=dx*dx+dy*dy;best=-1;pos=None
        for i in range(first+1,last):
            px,py=points[i];t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/den)) if den else 0;d=(px-ax-t*dx)**2+(py-ay-t*dy)**2
            if d>best:best=d;pos=i
        if best>tol2 and pos is not None:keep.add(pos);stack.extend([(first,pos),(pos,last)])
    result=[points[i] for i in sorted(keep)]
    return result if len(result)>=4 else points
features=[];original=0;reduced=0;rings=0
gml=SOURCE/'Mapa/Mapa/COL_ADM2_GML.gml';ns={'g':'http://www.opengis.net/gml'}
for _,el in E.iterparse(str(gml),events=('end',),tag='{http://www.opengis.net/gml}featureMember'):
    ft=el[0];props={E.QName(c).localname:c.text for c in ft if len(c)==0};geo=(props.get('ADM2_NATC') or '').zfill(5);polys=[]
    for polygon in ft.findall('.//g:Polygon',ns):
        rs=[]
        for coord in polygon.findall('.//g:coordinates',ns):
            pts=[[float(n) for n in p.split(',')[:2]] for p in coord.text.split()];original+=len(pts);rings+=1
            simp=simplify(pts);reduced+=len(simp);rs.append([[round(x,5),round(y,5)] for x,y in simp])
        polys.append(rs)
    features.append({'type':'Feature','properties':{'geo':geo,'name':props.get('ADM2_ISON'), 'dp':(props.get('ADM1_NATC') or geo[:2]).zfill(2)},'geometry':{'type':'MultiPolygon','coordinates':polys}})
    el.clear()
    while el.getprevious() is not None:del el.getparent()[0]
geo={'type':'FeatureCollection','features':features,'meta':{'source':gml.name,'crs':'EPSG:4326; coordenadas longitud, latitud','simplification_tolerance_degrees':.0008,'all_rings_retained':rings,'original_vertices':original,'display_vertices':reduced,'note':'Simplificación solo visual; ningún polígono/isla se elimina. No se usa geometría simplificada para calcular incidencias.'}}
(LAB/'assets/maps/municipios_colombia.js').write_text('window.COLOMBIA_MAP='+json.dumps(geo,ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
print('Mapa:',json.dumps({'features':len(features),**geo['meta']}),flush=True)
