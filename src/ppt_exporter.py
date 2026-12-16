"""Exporta una diapositiva nativa desde una plantilla. Sin imágenes de gráficos.

Se modifica DrawingML del PPTX original y se incrusta un libro XLSX coincidente.
La plantilla fue creada con Artifact Tool siguiendo TEMPLATE_ESP.pptx.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from io import BytesIO
from lxml import etree as E
from openpyxl import Workbook
import math,re

NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
REL='http://schemas.openxmlformats.org/package/2006/relationships'
ODREL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
ROOT=Path(__file__).resolve().parents[1]
def xml(x):return E.tostring(x,xml_declaration=True,encoding='UTF-8',standalone=True)
def fmt(v,dec=2):
    if v is None:return 'No calculable'
    s=f'{float(v):,.{dec}f}'.rstrip('0').rstrip('.') if dec else f'{int(v):,}'
    return s.replace(',','@').replace('.',',').replace('@','.')
def clean(t,maxlen=600):return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(t))[:maxlen]
def make_summary(payload,template=None):
    s=payload['selection'];k=payload['kpis'];annual=payload['annual'];findings=payload.get('findings',[])
    if not isinstance(annual,list) or not 1<=len(annual)<=40:raise ValueError('La serie debe tener entre 1 y 40 años.')
    for r in annual:
        if not isinstance(r.get('year'),(int,float)) or not 1900<=r['year']<=2100 or not isinstance(r.get('n'),(int,float)) or not math.isfinite(r['n']) or r['n']<0:raise ValueError('Serie anual inválida.')
    label=clean(s.get('label','Territorio'),90);year=int(s['year']);cut=int(s['cut'])
    if not 1<=cut<=53:raise ValueError('Corte de semanas inválido.')
    n=k.get('n',0);old=k.get('previous');change=k.get('change')
    brief1=f"{fmt(n,0)} confirmados. "+(f"Frente a {fmt(old,0)} al mismo corte previo ({fmt(change)} %)." if old is not None and change is not None else 'Comparación previa no calculable.')
    brief2=clean(findings[1].get('observation','Sin hallazgo territorial.'),160) if len(findings)>1 else 'Sin hallazgo territorial.'
    brief3=clean(findings[2].get('observation','Sin evaluación temporal.'),150)+' Señales por verificar.' if len(findings)>2 else 'Sin evaluación temporal.'
    texts={'{{SUBTITLE}}':f'{label} · {year} · semanas 1–{cut} · extracto de confirmados', '{{N}}':fmt(n,0),'{{RATE}}':fmt(k.get('incidence')),'{{RATE1}}':fmt(k.get('incidence_u1')), '{{MUNICIPIOS}}':fmt(k.get('municipality_count',0),0),'{{FINDING1}}':brief1,'{{FINDING2}}':brief2,'{{FINDING3}}':brief3,'{{SOURCE}}':f'Fuente: archivos aportados + DANE. Corte SE {cut}. Geografía de procedencia. Señales exploratorias; no prueban brote ni causalidad.'}
    with ZipFile(template or ROOT/'assets/templates/resumen_base.pptx') as z:parts={i.filename:z.read(i.filename) for i in z.infolist()}
    slidefiles=[n for n in parts if re.fullmatch(r'ppt/slides/slide\d+.xml',n)]
    for name in slidefiles:
        tree=E.fromstring(parts[name]);
        for t in tree.findall('.//a:t',NS):
            if t.text in texts:t.text=texts[t.text]
        # Eliminar campo automático de número heredado; conservar pie de autoría.
        for f in tree.findall('.//a:fld',NS):
            if f.get('type')=='slidenum':f.getparent().remove(f)
        parts[name]=xml(tree)
    chartname=next(n for n in parts if n.endswith('.xml') and '/charts/chart' in n)
    ch=E.fromstring(parts[chartname]);ser=ch.find('.//c:ser',NS)
    for key,kind,vals,col in [('cat','str',[str(int(r['year'])) for r in annual],'A'),('val','num',[r['n'] for r in annual],'B')]:
        parent=ser.find('c:'+key,NS)
        for child in list(parent):parent.remove(child)
        ref=E.SubElement(parent,'{'+NS['c']+'}'+kind+'Ref');E.SubElement(ref,'{'+NS['c']+'}f').text=f"Datos!${col}$2:${col}${len(annual)+1}"
        cache=E.SubElement(ref,'{'+NS['c']+'}'+kind+'Cache')
        if kind=='num':E.SubElement(cache,'{'+NS['c']+'}formatCode').text='0'
        E.SubElement(cache,'{'+NS['c']+'}ptCount',val=str(len(vals)))
        for i,v in enumerate(vals):pt=E.SubElement(cache,'{'+NS['c']+'}pt',idx=str(i));E.SubElement(pt,'{'+NS['c']+'}v').text=str(v)
    wb=Workbook();ws=wb.active;ws.title='Datos';ws.append(['Año','Confirmados'])
    for r in annual:ws.append([str(int(r['year'])),r['n']])
    ws.column_dimensions['A'].width=14;ws.column_dimensions['B'].width=20
    stream=BytesIO();wb.save(stream);parts['ppt/embeddings/tosferina_datos.xlsx']=stream.getvalue()
    # Desde ppt/slides/charts/ hasta ppt/embeddings/.
    parent=Path(chartname).parent.as_posix();depth=len(parent.split('/'))-1
    relpath=parent+'/_rels/'+Path(chartname).name+'.rels';rels=E.Element('{'+REL+'}Relationships',nsmap={None:REL})
    E.SubElement(rels,'{'+REL+'}Relationship',Id='rIdWorkbook',Type=ODREL+'/package',Target='../'*depth+'embeddings/tosferina_datos.xlsx');parts[relpath]=xml(rels)
    ext=ch.find('c:externalData',NS)
    if ext is None:ext=E.SubElement(ch,'{'+NS['c']+'}externalData')
    ext.set('{'+ODREL+'}id','rIdWorkbook');E.SubElement(ext,'{'+NS['c']+'}autoUpdate',val='0');parts[chartname]=xml(ch)
    ct=E.fromstring(parts['[Content_Types].xml'])
    if not any(e.get('Extension')=='xlsx' for e in ct):E.SubElement(ct,'{'+CT+'}Default',Extension='xlsx',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    parts['[Content_Types].xml']=xml(ct)
    # Guardar las observaciones completas en notas, no recortarlas en secreto.
    for name in [n for n in parts if re.fullmatch(r'ppt/notesSlides/notesSlide\d+.xml',n)]:
        tree=E.fromstring(parts[name]);t=tree.find('.//a:t',NS)
        if t is not None:t.text=clean('Resumen de vigilancia. '+str(payload.get('source',''))+'\n\n'+'\n\n'.join(str(f.get('title',''))+'\n'+str(f.get('observation',''))+'\n'+str(f.get('meaning','')) for f in findings),10000)
        parts[name]=xml(tree)
    result=BytesIO()
    with ZipFile(result,'w',ZIP_DEFLATED) as z:
        for name,b in parts.items():z.writestr(name,b)
    return result.getvalue()
