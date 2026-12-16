"""Informes editables desde un corte congelado, sin LLM ni envío externo."""
from datetime import datetime
from pathlib import Path
import hashlib,json
from docx import Document
from docx.shared import Inches,Pt,RGBColor

def report(snapshot,path,label='SITREP'):
    from .analytics import integer
    s=dict(snapshot)
    for k in ('casos','expuestos','hospitalizados','fallecidos','muestras_tomadas','resultados_disponibles'):s[k]=integer(s.get(k),k)
    if s['casos']>s['expuestos']:raise ValueError('Casos supera expuestos: revisar denominador.')
    for k in ('hospitalizados','fallecidos'):
        if s[k]>s['casos']:raise ValueError(k+' supera casos.')
    if s['resultados_disponibles']>s['muestras_tomadas']:raise ValueError('Resultados supera muestras.')
    detection=datetime.fromisoformat(s['deteccion']);cut=datetime.fromisoformat(s['corte'])
    if not detection.tzinfo or not cut.tzinfo:raise ValueError('Fechas requieren zona horaria, por ejemplo -05:00.')
    elapsed=(cut-detection).total_seconds()/3600
    if elapsed<0:raise ValueError('Corte anterior a detección.')
    canonical=json.dumps(s,sort_keys=True,ensure_ascii=False).encode();sha=hashlib.sha256(canonical).hexdigest()
    doc=Document();normal=doc.styles['Normal'];normal.font.name='Arial';normal.font.size=Pt(10)
    doc.sections[0].header.paragraphs[0].text='IA EN VIGILANCIA · SILVANA + COMPIS · EJERCICIO DOCENTE'
    doc.add_heading(f'{label} | {s["evento"]}',0)
    doc.add_paragraph('BORRADOR PARA REVISIÓN — SIN ENVÍO AUTOMÁTICO',style='Subtitle')
    doc.add_paragraph(f'Lugar: {s["lugar"]}\nCorte: {s["corte"]}\nDetección: {s["deteccion"]}\nTiempo transcurrido: {elapsed:g} horas\nResponsable: {s["responsable"]}')
    doc.add_heading('1. Situación conocida al corte',1)
    attack=100*s['casos']/s['expuestos'] if s['expuestos'] else None
    doc.add_paragraph(f'Se registran {s["casos"]} casos entre {s["expuestos"]} personas expuestas. '+(f'Proporción de ataque preliminar: {attack:.1f} %.' if attack is not None else 'Proporción no calculable: denominador cero.'))
    table=doc.add_table(rows=1, cols=2);table.style='Light Shading Accent 1'
    table.rows[0].cells[0].text='Indicador';table.rows[0].cells[1].text='Valor al corte'
    for k in ('hospitalizados','fallecidos','muestras_tomadas','resultados_disponibles'):
        c=table.add_row().cells;c[0].text=k.replace('_',' ').capitalize();c[1].text=str(s[k])
    doc.add_heading('2. Hipótesis en evaluación',1);doc.add_paragraph(s['hipotesis'])
    for title,key in [('3. Acciones realizadas o en curso','acciones'),('4. Información pendiente','pendientes')]:
        doc.add_heading(title,1)
        for item in s[key]:doc.add_paragraph(item,style='List Bullet')
    doc.add_heading('5. Interpretación y decisión profesional',1)
    doc.add_paragraph('Completar por el equipo: definición de caso y sus cambios; tiempo, lugar y persona; curva epidémica; resultados con denominadores; comparación con el corte anterior; nivel de riesgo, responsables, recursos y próximo corte. No inferir etiología, causalidad o cierre desde estos conteos.')
    doc.add_heading('6. Trazabilidad y aprobación',1)
    doc.add_paragraph('Fuente: '+s['fuente']+'\nSHA-256 del corte: '+sha+'\nRevisó: __________________  Fecha: __________\nAutorizó: ________________  Destino: __________')
    doc.add_paragraph('Regla de reporte: lineamientos INS 2026 usan SITREP según la situación; ETA conserva informes 24/48/72 horas y final. Sarampión tiene requisitos específicos. Esta plantilla docente no sustituye formatos oficiales. [S02, S03]')
    Path(path).parent.mkdir(parents=True,exist_ok=True);doc.save(path)
    return {'sha256':sha,'horas':elapsed,'tasa_ataque':attack,'casos':s['casos']}
