import unittest,tempfile,json,io
from pathlib import Path
from openpyxl import Workbook
from docx import Document
from src.importer import aggregate_xlsx
from src.report_builder import build_report,validate
from src.learning import oportunidad_suero

class ImportTests(unittest.TestCase):
    def test_filters_and_missing_weeks(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.xlsx';w=Workbook();s=w.active;s.append(['COD_EVE','ANO','SEMANA','AJUSTE','COD_DPTO_O','CONSECUTIVE'])
            for r in [[210,2025,1,3,5,1],[210,2025,1,6,5,2],[220,2025,2,3,5,3],[210,2025,3,3,999,4],[210,2025,4,3,5,5]]:s.append(r)
            w.save(p);a=aggregate_xlsx(p);self.assertEqual(a['rows'],[[2025,1,'USER',1],[2025,4,'USER',1]]);self.assertEqual(a['audit']['incluidos'],2);self.assertEqual(a['audit']['ajuste_excluido'],1)
    def test_duplicate_stops(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.xlsx';w=Workbook();s=w.active;s.append(['COD_EVE','ANO','SEMANA','AJUSTE','COD_DPTO_O','CONSECUTIVE']);s.append([210,2025,1,3,5,1]);s.append([210,2025,1,3,5,1]);w.save(p)
            with self.assertRaises(ValueError):aggregate_xlsx(p)
    def test_schema_stops(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.xlsx';w=Workbook();w.active.append(['Sin esquema']);w.save(p)
            with self.assertRaises(ValueError):aggregate_xlsx(p)
class ReportTests(unittest.TestCase):
    def payload(self):return dict(kind='brote24',place='Municipio ficticio',owner='Equipo',cut='2026-10-02T10:00',source='Sintético',definition='Definición docente',background='Contexto',findings='Hallazgos',actions='Revisar | Equipo | Pendiente',detection='2026-10-01T10:00',version='1',exposed=60,cases=18,hospital=2,samples=8,results=3)
    def test_attack_and_word(self):
        p=self.payload();self.assertEqual(validate(p),24);doc=Document(io.BytesIO(build_report(p)));text=' '.join(c.text for t in doc.tables for r in t.rows for c in r.cells);self.assertIn('30.0%',text);self.assertIn('18',text)
    def test_bad_counts(self):
        p=self.payload();p['cases']=61
        with self.assertRaises(ValueError):build_report(p)
    def test_bad_cut(self):
        p=self.payload();p['cut']='2026-09-30T10:00'
        with self.assertRaises(ValueError):build_report(p)
if __name__=='__main__':unittest.main()
