"""Lectura local y exportación de agregados. Nunca transmite datos."""
from pathlib import Path
import csv,json,hashlib
from openpyxl import load_workbook,Workbook

def read_table(path,sheet=None):
    p=Path(path)
    if p.suffix.lower()=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
    if p.suffix.lower()!='.xlsx':raise ValueError('Use .xlsx o .csv; no se ejecutan macros.')
    wb=load_workbook(p,read_only=True,data_only=True)
    try:
        ws=wb[sheet] if sheet else wb.worksheets[0]
        it=ws.iter_rows(values_only=True); headers=[str(x or '').strip() for x in next(it)]
        if len(set(headers))!=len(headers) or '' in headers:raise ValueError('Encabezados vacíos o duplicados.')
        return [dict(zip(headers,row)) for row in it if any(v is not None for v in row)]
    finally:wb.close()

def safe_cell(v):
    if isinstance(v,str) and v[:1] in ('=','+','-','@'):return "'"+v
    return v

def write_csv(path,rows):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    if not rows:return
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
        for r in rows:w.writerow({k:safe_cell(v) for k,v in r.items()})

def write_xlsx(path,sheets):
    wb=Workbook();wb.remove(wb.active)
    for name,rows in sheets.items():
        ws=wb.create_sheet(name)
        if rows:
            ws.append(list(rows[0]))
            for r in rows:ws.append([safe_cell(r.get(k)) for k in rows[0]])
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(34,max(14,len(str(col[0].value or ''))+2))
    Path(path).parent.mkdir(parents=True,exist_ok=True);wb.save(path)

def digest(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def inspect_sivigila(path):
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        ws=wb['Datos'] if 'Datos' in wb.sheetnames else wb.worksheets[0]
        headers=[str(x or '') for x in next(ws.iter_rows(max_row=1,values_only=True))]
        return {'hoja':ws.title,'filas_declaradas':ws.max_row,'columnas':headers,'nota':'No se muestran registros individuales.'}
    finally:wb.close()

def inspect_states(path,sheet='Datos',column='nom_est_f_caso'):
    """Inventario de categorías de estado final, sin devolver filas individuales."""
    from collections import Counter
    wb=load_workbook(path,read_only=True,data_only=True)
    try:
        ws=wb[sheet];it=ws.iter_rows(values_only=True)
        header=[str(x or '').strip() for x in next(it)]
        if column not in header:return {'estados':[], 'nota':'No se encontró la columna de estado final; adaptar mapeo.'}
        j=header.index(column);counter=Counter()
        for row in it:
            if any(x is not None for x in row):counter[str(row[j] or '').strip()]+=1
        if len(counter)>100:raise ValueError('Más de 100 categorías: verificar que la columna representa estados, no identificadores.')
        return {'estados':[{'valor':k,'filas':v} for k,v in sorted(counter.items())]}
    finally:wb.close()

def aggregate_sivigila(paths,config):
    """Una exportación final por año. Estados de caso aprobados explícitamente.
    Detecta claves duplicadas y se detiene; no resuelve ajustes a ciegas.
    No rellena semanas ausentes con cero.
    """
    from collections import Counter
    from .analytics import integer
    if not config.get('confirmar_exportacion_final_por_ano') or not config.get('estados_incluir'):
        raise ValueError('Configure estados_incluir y confirme una exportación final por año tras revisar el diccionario.')
    mapping=config['columnas']; allowed={str(s).strip() for s in config['estados_incluir']}
    counts=Counter();seen=set();audit={'filas_leidas':0,'incluidas':0,'otro_evento':0,'estado_excluido':0,'fuentes':[]}
    for p in paths:
        wb=load_workbook(p,read_only=True,data_only=True)
        try:
            ws=wb[config.get('hoja','Datos')];it=ws.iter_rows(values_only=True)
            header=[str(x or '').strip() for x in next(it)]; idx={k:header.index(v) for k,v in mapping.items()}
            audit['fuentes'].append({'nombre':Path(p).name,'sha256':digest(p)})
            for row in it:
                if not any(x is not None for x in row):continue
                audit['filas_leidas']+=1
                def v(k):return row[idx[k]]
                if str(v('evento')).removesuffix('.0')!=str(config['evento']):audit['otro_evento']+=1;continue
                if str(v('estado')).strip() not in allowed:audit['estado_excluido']+=1;continue
                year=integer(v('ano'),'Año',1900,2200); week=integer(v('semana'),'Semana',1,53)
                case=str(v('id') or '').strip()
                if not case:raise ValueError('Identificador vacío en registro incluido; revisar localmente.')
                key=(year,str(config['evento']),case)
                if key in seen:raise ValueError('Identificador repetido: resolver ajustes y duplicados antes de continuar.')
                seen.add(key)
                dep=str(integer(v('departamento'),'Departamento',0,99)).zfill(2)
                mun=integer(v('municipio'),'Municipio',0,99999)
                territory=str(mun).zfill(5) if mun>999 else dep+str(mun).zfill(3)
                if not territory.startswith(dep):raise ValueError('Código municipal incompatible con departamento.')
                counts[(str(config['evento']),territory,year,week)]+=1;audit['incluidas']+=1
        finally:wb.close()
    rows=[dict(evento=k[0],territorio=k[1],ano=k[2],semana=k[3],casos=n,completa=0) for k,n in sorted(counts.items())]
    audit['nota']='completa=0 por defecto: verificar cierre, calendario y silencios; luego marcar 1. Sin imputación de ceros. Semana de notificación ANO/SEMANA.'
    assert sum(r['casos'] for r in rows)==audit['incluidas']
    return rows,audit
