import tempfile
import unittest
from pathlib import Path
from openpyxl import Workbook
from reprocesar_dengue import rebuild


class RebuildTests(unittest.TestCase):
    def fixture(self, folder, duplicate=False, country=170):
        w = Workbook(); s = w.active
        s.append(['COD_EVE', 'ANO', 'SEMANA', 'AJUSTE', 'COD_DPTO_O', 'CONSECUTIVE', 'COD_PAIS_O'])
        s.append([210, 2025, 1, 0, '05', 1, country])
        s.append([210, 2025, 53, 0, '11', 1 if duplicate else 2, 170])
        s.append([210, 2025, 1, 6, '05', 3, 170])
        s.append([220, 2025, 1, 0, '05', 4, 170])
        w.save(folder / 'Datos_2025_210.xlsx')

    def test_aggregation_and_week53(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.fixture(p)
            r = rebuild(p, p / 'out')
            self.assertEqual(sum(x[3] for x in r['rows'] if x[2] == 'COL'), 2)
            self.assertIn([2025, 53, 'COL', 1], r['rows'])
            self.assertEqual(r['audit'][0]['ajuste_excluido'], 1)
            with self.assertRaises(ValueError): rebuild(p, p / 'out')

    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.fixture(p, duplicate=True)
            with self.assertRaises(ValueError): rebuild(p, p / 'out')

    def test_country_conflict_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t); self.fixture(p, country=604)
            with self.assertRaises(ValueError): rebuild(p, p / 'out')
