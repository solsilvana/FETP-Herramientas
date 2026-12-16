import unittest,tempfile,json,io
from pathlib import Path
from datetime import date
from zipfile import ZipFile
from lxml import etree as E
from openpyxl import Workbook,load_workbook
from src.tosferina_importer import day,age_group,aggregate_cases,read_population
from src.ppt_exporter import make_summary

class PipelineTests(unittest.TestCase):
    def test_dates_and_ages(self):
        self.assertEqual(day('16/06/2025 12:00:00 a.\u00a0m.'),date(2025,6,16))
        self.assertIsNone(day('31/02/2025 12:00:00 a.m.'))
        self.assertEqual(age_group(11,2),'<1');self.assertEqual(age_group(12,2),'1-4')
        self.assertEqual(age_group(4,1),'1-4');self.assertEqual(age_group(5,1),'5-9')
        self.assertEqual(age_group(-1,1),'Sin edad')
    def test_import_final_classification_and_duplicates(self):
        with tempfile.TemporaryDirectory() as t:
            w=Workbook();s=w.active;s.title='Datos'
            s.append(['ANO','SEMANA','COD_EVE','COD_PAIS_O','COD_DPTO_O','COD_MUN_O','EDAD','UNI_MED','Estado_final_de_caso','AJUSTE','CONSECUTIVE','FEC_CON','FEC_NOT'])
            row=[2025,10,800,170,5,1,8,2,3,0,1,'10/03/2025 12:00:00 a. m.','12/03/2025 12:00:00 a. m.']
            s.append(row);s.append(row);other=row.copy();other[3]=862;other[10]=2;s.append(other)
            discarded=row.copy();discarded[8]=6;discarded[9]=3;discarded[10]=3;s.append(discarded)
            p=Path(t)/'casos.xlsx';w.save(p);v=aggregate_cases(p)
            self.assertEqual(sum(r['n'] for r in v['cells']),1)
            self.assertEqual(v['audit']['exact_duplicates_removed'],1)
            self.assertEqual(v['cells'][0]['geo'],'05001');self.assertEqual(v['cells'][0]['delay_sum'],2)
    def test_population_invalid_and_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'p.csv';p.write_text('year,geo,total,male,female,u1,u5\n2025,05001,100,50,50,1,5\n2025,05001,100,50,50,1,5\n')
            with self.assertRaises(ValueError):read_population(p)
            p.write_text('year,geo,total,male,female,u1,u5\n2025,05001,nan,50,50,1,5\n')
            with self.assertRaises(ValueError):read_population(p)
    def test_editable_ppt_contains_matching_workbook(self):
        p={'selection':{'label':'Prueba <local>','year':2025,'cut':40},'kpis':{'n':7,'incidence':2,'incidence_u1':12,'municipality_count':1},'annual':[{'year':2024,'n':3},{'year':2025,'n':7}],'findings':[],'source':'Sintético'}
        b=make_summary(p);z=ZipFile(io.BytesIO(b));self.assertEqual(z.testzip(),None)
        chart=next(n for n in z.namelist() if n.endswith('.xml') and '/charts/chart' in n)
        tree=E.fromstring(z.read(chart));ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
        self.assertEqual(tree.xpath('//c:val/c:numRef/c:numCache/c:pt/c:v/text()',namespaces=ns),['3','7'])
        wb=load_workbook(io.BytesIO(z.read('ppt/embeddings/tosferina_datos.xlsx')),data_only=True)
        self.assertEqual(list(wb.active.values),[('Año','Confirmados'),('2024',3),('2025',7)])
        self.assertIn('Prueba &lt;local&gt;',z.read('ppt/slides/slide1.xml').decode())
        self.assertNotIn('{{',z.read('ppt/slides/slide1.xml').decode())

if __name__=='__main__':unittest.main()
