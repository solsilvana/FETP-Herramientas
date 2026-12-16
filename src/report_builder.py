"""Un corte estructurado produce texto y tablas editables en Word. No usa un LLM."""
import base64, io, math
from datetime import datetime
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image,ImageDraw

BLUE='1599D2'; NAVY='073860'; PINK='F3669C'
def shade(cell,color):
    prop=cell._tc.get_or_add_tcPr();el=OxmlElement('w:shd');el.set(qn('w:fill'),color);prop.append(el)
def table(doc,headers,rows):
    t=doc.add_table(rows=1,cols=len(headers));t.style='Table Grid'
    for c,v in zip(t.rows[0].cells,headers):
        c.text=str(v);shade(c,BLUE)
        for run in c.paragraphs[0].runs:run.font.color.rgb=RGBColor(255,255,255);run.bold=True
    for row in rows:
        for c,v in zip(t.add_row().cells,row):c.text=str(v)
    return t
def people_chart(cases,exposed):
    n=min(60,max(1,exposed));per=max(1,math.ceil(exposed/n));im=Image.new('RGB',(1200,330),'white');d=ImageDraw.Draw(im)
    for i in range(n):
        x=25+(i%20)*58;y=15+(i//20)*100;color='#F3669C' if i*per<cases else '#D2DFE8'
        d.ellipse((x+13,y,x+31,y+18),fill=color);d.rounded_rectangle((x+7,y+23,x+37,y+65),radius=8,fill=color);d.line((x+15,y+55,x+12,y+85),fill=color,width=9);d.line((x+29,y+55,x+32,y+85),fill=color,width=9)
    b=io.BytesIO();im.save(b,format='PNG');b.seek(0);return b,per
def validate(p):
    if p.get('kind') not in ('periodico','brote24','brote72'):raise ValueError('Tipo de informe inválido.')
    for name in ['place','owner','cut','source','definition','background','findings','actions','detection','version']:
        if not isinstance(p.get(name),str) or len(p[name])>12000:raise ValueError('Texto inválido: '+name)
    for k in ['exposed','cases','hospital','samples','results']:
        if type(p.get(k)) not in (int,float) or int(p[k])!=p[k] or not 0<=p[k]<=10**8:raise ValueError('Conteo inválido: '+k)
    start=datetime.fromisoformat(p['detection']);cut=datetime.fromisoformat(p['cut'])
    if cut<start:raise ValueError('El corte no puede preceder a la detección.')
    if p['kind']!='periodico' and (p['cases']>p['exposed'] or p['hospital']>p['cases'] or p['results']>p['samples']):raise ValueError('Conteos incoherentes.')
    return (cut-start).total_seconds()/3600
def build_report(p):
    hours=validate(p);period=p['kind']=='periodico';d=Document();sec=d.sections[0];sec.top_margin=Inches(.65);sec.bottom_margin=Inches(.65)
    normal=d.styles['Normal'];normal.font.name='Segoe UI';normal.font.size=Pt(10);normal.paragraph_format.space_after=Pt(7)
    for sty in ['Title','Heading 1','Heading 2']:d.styles[sty].font.name='Segoe UI';d.styles[sty].font.color.rgb=RGBColor.from_string(NAVY)
    sec.header.paragraphs[0].text='IA EN SALUD  /  SILVANA + COMPIS  /  BORRADOR DOCENTE'
    sec.footer.paragraphs[0].text='@solsilvanazb_episig · Revisar cifras, fuentes y conclusiones antes de compartir.'
    d.add_paragraph('INFORMACIÓN PARA DECIDIR',style='Subtitle')
    title='Informe periódico de dengue' if period else 'Informe de brote · corte '+('24' if p['kind']=='brote24' else '72')+' horas'
    d.add_heading(title,0);d.add_paragraph(p['place'],style='Subtitle')
    table(d,['Corte','Versión','Responsable'],[[p['cut'].replace('T',' '),p['version'],p['owner']]])
    d.add_paragraph('Estado: BORRADOR PARA REVISIÓN. Este archivo no se envía ni se publica automáticamente.')
    if period:
        data=p.get('dengue',{});rows=data.get('rows',[])
        if not rows or len(rows)>53:raise ValueError('El informe periódico requiere un corte de dengue válido.')
        total=sum(r['observado'] for r in rows if r.get('observado') is not None)
        table(d,['Unidad','Registros del corte','Última semana'],[['Registros 210',f'{total:,}',data.get('last_week','ND')]])
        d.add_paragraph('Fuente: '+str(data.get('source','No registrada')))
    else:
        attack='No definida (denominador cero)' if not p['exposed'] else f"{100*p['cases']/p['exposed']:.1f}%"
        table(d,['Expuestos','Casos','Proporción de ataque','Horas reales desde detección'],[[p['exposed'],p['cases'],attack,f'{hours:.1f}']])
        pic,per=people_chart(p['cases'],p['exposed']);d.add_picture(pic,width=Inches(6.3))
        d.add_paragraph(f"Figura 1. Pictograma del corte. Cada figura representa hasta {per} persona(s); el valor exacto es {p['cases']}/{p['exposed']}. Fuente: {p['source']}.",style='Caption')
    sections=[('1. Antecedentes y pregunta',p['background']),('2. Objetivo','Describir el corte, identificar información pendiente y organizar las acciones del equipo.'),('3. Metodología y definición', 'Registros de código 210, ajustes distintos de 6/D, ANO y SEMANA de notificación, territorio de ocurrencia. No se dispone de identificador para conciliar episodios individuales de 30 días.' if period else p['definition'])]
    for head,body in sections:d.add_heading(head,1);d.add_paragraph(body)
    d.add_heading('4. Resultados de este corte',1);d.add_paragraph(p['findings'])
    if not period:table(d,['Hospitalizados','Muestras tomadas','Resultados disponibles'],[[p['hospital'],p['samples'],p['results']]])
    png=p.get('chart_png','')
    if png:
        if not png.startswith('data:image/png;base64,') or len(png)>12_000_000:raise ValueError('Figura PNG inválida o demasiado grande.')
        raw=base64.b64decode(png.split(',',1)[1],validate=True);im=Image.open(io.BytesIO(raw))
        if im.width*im.height>20_000_000:raise ValueError('Dimensiones de figura excesivas.')
        d.add_picture(io.BytesIO(raw),width=Inches(6.3));d.add_paragraph('Figura. '+('Canal del corte seleccionado. Tabla de cálculo adjunta a continuación.' if period else 'Línea de tiempo del caso de práctica C01. Es una historia individual, no la curva de todo el brote.'),style='Caption')
    if period:
        d.add_paragraph('Referencia histórica: '+', '.join(map(str,data.get('years',[])))+'. Método: '+str(data.get('method'))+'.')
        tail=[r for r in rows if r.get('observado') is not None][-8:]
        table(d,['SE','Observado','Centro','Límite superior','O/E'],[[r['semana'],r['observado'],round(r['centro'],1) if r.get('centro') is not None else 'ND',round(r['ls'],1) if r.get('ls') is not None else 'ND',round(r['oe'],2) if r.get('oe') is not None else 'ND'] for r in tail])
        d.add_paragraph('Se muestran las últimas ocho semanas con dato. El CSV del módulo Dengue conserva las 52 semanas y la referencia histórica.')
    d.add_heading('5. Acciones y responsables',1)
    actions=[]
    for line in p['actions'].splitlines():
        if line.strip():a=[x.strip() for x in line.split('|')];actions.append((a+['Sin asignar','Pendiente'])[:3])
    table(d,['Acción','Responsable','Estado'],actions)
    d.add_heading('6. Interpretación, limitaciones y pendientes',1)
    d.add_paragraph('No se generó una conclusión causal automática. Complete la interpretación con la investigación, el laboratorio y la revisión del territorio. Las hipótesis de la red no establecen transmisión.')
    d.add_paragraph('Para dengue: faltan el código 220, la depuración por persona y episodio, la validación de completitud y los denominadores. Para brotes: los conteos del formulario y los casos ficticios de la red no deben sumarse; son ejercicios independientes.')
    d.add_paragraph('Periodicidad: verificar la norma vigente del evento. Los escenarios 24/72 horas permiten practicar actualizaciones; no representan una exigencia universal vigente. Consultar protocolo de dengue v07 (2024) y lineamientos nacionales 2026 con fe de erratas.')
    d.add_heading('7. Revisión y trazabilidad',1);table(d,['Revisó','Fecha','Cambios solicitados'],[['________________','________________','________________']])
    d.add_paragraph('Motor: src/report_builder.py. Entrada: JSON del corte. La cifra total del informe periódico se recalcula de la tabla; el texto narrativo proviene de los campos completados por el equipo.')
    d.add_paragraph('Fuentes técnicas: https://www.ins.gov.co/buscador-eventos/Lineamientos/Pro_Dengue.pdf · https://www.ins.gov.co/buscador-eventos/Lineamientos/Pro_Sarampi%C3%B3n_Rubeola.pdf')
    out=io.BytesIO();d.save(out);return out.getvalue()
