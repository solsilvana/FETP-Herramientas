"""Reproduce agregados nacionales/departamentales sin exportar filas individuales.

Uso: python reprocesar_dengue.py --entrada "carpeta Excel" --salida "salida_nueva"
No modifica los Excel. Se detiene ante claves repetidas o faltantes.
"""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
from src.importer import REQUIRED, DEPS, norm


def rebuild(input_dir, output_dir):
    paths = sorted(Path(input_dir).glob('Datos_*_210.xlsx'))
    if not paths:
        raise ValueError('No hay archivos Datos_*_210.xlsx en la carpeta indicada.')
    output = Path(output_dir)
    if output.exists() and any(output.iterdir()):
        raise ValueError('Use una carpeta de salida nueva o vacía para conservar las versiones.')
    totals, audits, states = Counter(), [], Counter()
    seen = set()
    for path in paths:
        wb = load_workbook(path, read_only=True, data_only=True)
        try:
            ws = wb[wb.sheetnames[0]]
            it = ws.iter_rows(values_only=True)
            names = [str(v or '').strip().upper() for v in next(it)]
            if len(names) != len(set(names)):
                raise ValueError(f'{path.name}: encabezados repetidos.')
            missing = set(REQUIRED) - set(names)
            if missing:
                raise ValueError(f'{path.name}: faltan {sorted(missing)}')
            ix = {n: names.index(n) for n in REQUIRED}
            country = names.index('COD_PAIS_O') if 'COD_PAIS_O' in names else None
            audit = Counter()
            for row in it:
                if not any(v is not None for v in row):
                    continue
                audit['filas_leidas'] += 1
                r = {k: norm(row[i]) if i < len(row) else '' for k, i in ix.items()}
                if r['COD_EVE'] != '210':
                    audit['otro_evento'] += 1
                    continue
                if r['AJUSTE'].upper() in ('6', 'D'):
                    audit['ajuste_excluido'] += 1
                    continue
                if not r['ANO'].isdigit() or not r['SEMANA'].isdigit() or not 1 <= int(r['SEMANA']) <= 53:
                    audit['tiempo_invalido'] += 1
                    continue
                dep = r['COD_DPTO_O'].zfill(2)
                if dep not in DEPS:
                    audit['geografia_no_reconocida'] += 1
                    continue
                # Los originales usados tenían país 170 en todas las filas incluidas.
                # Un archivo nuevo con otra combinación requiere conciliación explícita.
                if country is not None and norm(row[country]) != '170':
                    raise ValueError(f'{path.name}: departamento colombiano con país distinto de 170 o ausente; concilie.')
                key = (r['ANO'], r['COD_EVE'], r['CONSECUTIVE'])
                if not r['CONSECUTIVE'] or key in seen:
                    raise ValueError(f'{path.name}: clave ausente/repetida; concilie antes de agregar.')
                seen.add(key)
                year, week = int(r['ANO']), int(r['SEMANA'])
                totals[year, week, dep] += 1
                totals[year, week, 'COL'] += 1
                audit['incluidos'] += 1
            digest = hashlib.sha256()
            with path.open('rb') as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b''):
                    digest.update(chunk)
            audits.append(dict(file=path.name, sha256=digest.hexdigest(), sheet=ws.title, columns=ix, **audit))
            print(path.name, 'incluidos:', audit['incluidos'], flush=True)
        finally:
            wb.close()
    rows = [list(k) + [v] for k, v in sorted(totals.items())]
    template = json.loads((Path(__file__).parent / 'data/processed/dengue_agregado.json').read_text('utf-8'))
    template.update(rows=rows, audit=audits, states={}, years=sorted({r[0] for r in rows}),
                    source='Reprocesamiento local: ' + ', '.join(p.name for p in paths),
                    source_version='Archivos identificados por SHA256 en auditoría')
    output.mkdir(parents=True, exist_ok=True)
    data = json.dumps(template, ensure_ascii=False, separators=(',', ':'))
    (output / 'dengue_agregado.json').write_text(data, encoding='utf-8')
    (output / 'dengue_data.js').write_text('window.DENGUE_DATA=' + data + ';\n', encoding='utf-8')
    (output / 'auditoria_dengue.json').write_text(json.dumps(audits, ensure_ascii=False, indent=2), encoding='utf-8')
    with (output / 'dengue_semanal.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(template['columns'])
        writer.writerows(rows)
    return template


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entrada', required=True)
    parser.add_argument('--salida', required=True)
    args = parser.parse_args()
    rebuild(args.entrada, args.salida)
