"""Importador local, agregado y auditable. No infiere identidad ni episodios."""
import csv, json, hashlib
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook

REQUIRED = ['COD_EVE','ANO','SEMANA','AJUSTE','COD_DPTO_O','CONSECUTIVE']
DEPS = {'05','08','11','13','15','17','18','19','20','23','25','27','41','44','47','50','52','54','63','66','68','70','73','76','81','85','86','88','91','94','95','97','99'}
def norm(v):
    return str(v if v is not None else '').strip().removesuffix('.0')

def aggregate_xlsx(path, sheet=None, territory='COL'):
    path=Path(path); book=load_workbook(path,read_only=True,data_only=True)
    if sheet and sheet not in book.sheetnames: raise ValueError('Hoja inexistente: '+sheet)
    ws=book[sheet or book.sheetnames[0]];rows=ws.iter_rows(values_only=True)
    names=[str(x or '').strip().upper() for x in next(rows)]
    missing=set(REQUIRED)-set(names)
    if missing: book.close();raise ValueError('Faltan columnas: '+', '.join(sorted(missing)))
    if len(names)!=len(set(names)):book.close();raise ValueError('Encabezados duplicados; revise el archivo antes de agregar.')
    ix={n:names.index(n) for n in REQUIRED};audit=Counter();counts=Counter();seen=set()
    for row in rows:
        if not any(v is not None for v in row):continue
        audit['filas_leidas']+=1;r={k:norm(row[i]) if i<len(row) else '' for k,i in ix.items()}
        if r['COD_EVE']!='210':audit['otro_evento']+=1;continue
        if r['AJUSTE'].upper() in ('6','D'):audit['ajuste_excluido']+=1;continue
        if not r['ANO'].isdigit() or not r['SEMANA'].isdigit() or not 1<=int(r['SEMANA'])<=53:audit['tiempo_invalido']+=1;continue
        dep=r['COD_DPTO_O'].zfill(2)
        if dep not in DEPS:audit['geografia_no_reconocida']+=1;continue
        if territory!='COL' and dep!=territory:audit['otro_territorio']+=1;continue
        key=(r['ANO'],r['COD_EVE'],r['CONSECUTIVE'])
        if not r['CONSECUTIVE']:audit['clave_ausente']+=1
        elif key in seen:audit['clave_repetida']+=1
        seen.add(key);counts[(int(r['ANO']),int(r['SEMANA']))]+=1;audit['incluidos']+=1
    book.close()
    if audit['clave_repetida'] or audit['clave_ausente']:
        raise ValueError('Hay claves repetidas o ausentes. Detenga la agregación y concilie el original; no se elige una fila arbitrariamente.')
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):digest.update(block)
    return {'rows':[[a,s,'USER',n] for (a,s),n in sorted(counts.items())],
            'years':sorted({k[0] for k in counts}), 'audit':dict(audit), 'sha256':digest.hexdigest(),
            'sheet':ws.title,'territory':territory,'columns':ix,'file':path.name,
            'unit':'Registros 210; no deduplicados por persona ni episodio',
            'warnings':['No incluye código 220.','ANO/SEMANA se usan como vienen: semana de notificación.','Las semanas ausentes no se convierten en cero.','CONSECUTIVE no identifica a una persona entre episodios.']}

def export_aggregate(path,output,territory='COL'):
    result=aggregate_xlsx(path,territory=territory);out=Path(output);out.mkdir(parents=True,exist_ok=True)
    with (out/'agregado.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['ano','semana','registros']);w.writerows((r[0],r[1],r[3]) for r in result['rows'])
    (out/'auditoria.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result
