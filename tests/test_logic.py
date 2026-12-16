import unittest,tempfile,json,math
from pathlib import Path
from src.analytics import log_channel,sample_status,analyze_weekly,sarampion
from src.reports import report

class AnalyticalControls(unittest.TestCase):
    def test_constant_history(self):
        a,b,c=log_channel([10]*5);self.assertAlmostEqual(a,10);self.assertAlmostEqual(b,10);self.assertAlmostEqual(c,10)
    def test_zero_history(self):self.assertEqual(log_channel([0]*5),(0,0,0))
    def test_missing_not_zero(self):
        rows=[dict(evento='D',territorio='A',ano=y,semana=1,casos=10,completa=1) for y in (2020,2021,2022,2023,2025)]
        self.assertEqual(analyze_weekly(rows)['rows'][0]['estado'],'no_evaluable')
    def test_partial_week(self):
        rows=[dict(evento='D',territorio='A',ano=y,semana=1,casos=10,completa=int(y!=2025)) for y in range(2020,2026)]
        self.assertEqual(analyze_weekly(rows)['rows'][0]['estado'],'no_evaluable')
    def test_duplicate_blocks(self):
        r=dict(evento='D',territorio='A',ano=2025,semana=1,casos=10,completa=1)
        with self.assertRaises(ValueError):analyze_weekly([r,r])
    def test_fractional_counts(self):
        r=dict(evento='D',territorio='A',ano=2025,semana=1,casos=1.5,completa=1)
        with self.assertRaises(ValueError):analyze_weekly([r])
    def test_sample_boundaries(self):
        self.assertEqual(sample_status('2026-01-01','2026-01-31','suero')['estado'],'en_ventana_temporal')
        self.assertEqual(sample_status('2026-01-01','2026-02-01','suero')['estado'],'fuera_ventana_revisar')
        self.assertEqual(sample_status('2026-01-01','2026-01-15','respiratoria')['estado'],'ventana_ampliada_revisar')
        self.assertEqual(sample_status('2026-01-01','2026-01-12','orina')['estado'],'fuera_ventana_revisar')
        self.assertEqual(sample_status('2026-01-02','2026-01-01','suero')['estado'],'revisar_fecha_preexantema')
        self.assertEqual(sample_status('2026-01-01',None,'suero')['estado'],'sin_dato')
    def test_all_cases_denominator(self):
        out=sarampion([{'id_caso':'A','exantema':'2026-01-01','suero':'2026-01-02'},{'id_caso':'B','exantema':'2026-01-01'}],[])
        self.assertEqual(out['suero_denominador'],2);self.assertEqual(out['suero_porcentaje'],50)
    def test_contact_not_infection(self):
        c=[{'id_caso':'A','exantema':'2026-01-01'},{'id_caso':'B','exantema':'2026-01-14'}]
        out=sarampion(c,[{'fuente':'A','contacto':'B','fecha_contacto':'2026-01-03'}])
        self.assertEqual(out['edges'][0]['estado'],'hipotesis_compatible')
    def test_mmwr_constant(self):
        rows=[dict(evento='D',territorio='A',ano=y,semana=w,casos=10,completa=1) for y in range(2020,2026) for w in range(1,53)]
        row=next(r for r in analyze_weekly(rows)['rows'] if r['semana']==20)
        self.assertEqual(row['mmwr_observado'],40);self.assertEqual(row['mmwr_esperado'],40);self.assertEqual(row['mmwr_razon'],1)
    def test_no_future_baseline(self):
        r=dict(evento='D',territorio='A',ano=2025,semana=1,casos=10,completa=1)
        with self.assertRaises(ValueError):analyze_weekly([r],2025,[2021,2022,2023,2024,2025])
    def test_report_denominator(self):
        s=dict(casos=4,expuestos=3,hospitalizados=0,fallecidos=0,muestras_tomadas=0,resultados_disponibles=0)
        with self.assertRaises(ValueError):report(s,'never.docx')

    def test_investigation_requires_timezone(self):
        c={'id_caso':'A','exantema':'2026-01-01','notificacion':'2026-01-01T08:00:00','investigacion':'2026-01-02T08:00:00'}
        self.assertEqual(sarampion([c],[])['cases'][0]['investigacion_estado'],'requiere_zona_horaria')

    def test_investigation_exact_boundary(self):
        c={'id_caso':'A','exantema':'2026-01-01','notificacion':'2026-01-01T08:00:00-05:00','investigacion':'2026-01-03T08:00:00-05:00'}
        self.assertEqual(sarampion([c],[])['cases'][0]['investigacion_estado'],'48h_o_mas_revisar')

    def test_negative_transport_flag(self):
        c={'id_caso':'A','exantema':'2026-01-01','suero':'2026-01-03','recepcion':'2026-01-02'}
        self.assertEqual(sarampion([c],[])['cases'][0]['transporte_dias_estado'],'revisar_orden')

    def test_two_followup_anchors(self):
        out=sarampion([{'id_caso':'A','exantema':'2026-01-01'},{'id_caso':'B','exantema':'2026-01-14'}],[{'fuente':'A','contacto':'B','fecha_contacto':'2026-01-03'}])
        self.assertEqual(out['cases'][0]['fin_seguimiento_referencia'],'2026-01-31')
        self.assertEqual(out['edges'][0]['seguimiento_exposicion_referencia'],'2026-02-02')

if __name__=='__main__':unittest.main()
