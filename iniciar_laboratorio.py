"""Arranque v4: carpeta explicita, puerto exclusivo, bytes verificados y navegador.

El index y los graficos docentes se conservan sin modificaciones.
Ejecutar desde cualquier carpeta: python ruta/iniciar_laboratorio.py.
"""
from pathlib import Path
from datetime import datetime
from http.client import HTTPConnection
from zipfile import ZipFile
import argparse
import hashlib
import importlib.util
import io
import json
import os
import sys
import threading
import traceback
import webbrowser

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / 'logs'
CRITICAL = ['index.html', 'assets/css/style.css', 'assets/css/tableros.css',
            'assets/js/charts.js', 'assets/js/dengue_math.js', 'assets/js/dengue.js',
            'assets/js/tosferina.js', 'assets/js/app.js']

def log(text):
    try:
        LOGS.mkdir(exist_ok=True)
        with (LOGS / 'arranque_v4.txt').open('a', encoding='utf-8') as f:
            f.write(datetime.now().isoformat(timespec='seconds') + ' ' + text + '\n')
    except OSError:
        pass

def request(port, path, method='GET', payload=None, token=None, headers=None):
    conn = HTTPConnection('127.0.0.1', port, timeout=45)
    try:
        headers = dict(headers or {})
        if token:
            headers['X-Lab-Token'] = token
        if payload is not None:
            headers['Content-Type'] = 'application/json'
            payload = json.dumps(payload).encode('utf-8')
        conn.request(method, path, body=payload, headers=headers)
        response = conn.getresponse()
        body = response.read()
        if response.status != 200:
            raise RuntimeError('Respuesta HTTP ' + str(response.status) + ' en ' + path)
        return body, dict(response.getheaders())
    finally:
        conn.close()

def load_backend():
    """Importar exactamente el server.py vecino, nunca otro llamado server."""
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    spec = importlib.util.spec_from_file_location('ia_salud_backend_v4', ROOT / 'server.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    if Path(module.ROOT).resolve() != ROOT or module.VERSION != '4':
        raise RuntimeError('El backend no corresponde a la carpeta de la version 4.')
    return module

def verify_http(lab, port):
    identity = json.loads(request(port, '/api/identity')[0])
    if identity.get('instance') != lab.INSTANCE or Path(identity.get('root', '')).resolve() != ROOT:
        raise RuntimeError('Respondio una carpeta o una instancia diferente. No se abrira el navegador.')
    hashes = {}
    for name in CRITICAL:
        expected = (ROOT / name).read_bytes()
        # Cabecera futura intencional: tampoco debe recibirse una copia antigua 304.
        served, headers = request(port, '/' + name,
            headers={'If-Modified-Since': 'Sat, 01 Jan 2050 00:00:00 GMT'})
        if served != expected or headers.get('X-Laboratorio-Instancia') != lab.INSTANCE:
            raise RuntimeError('El archivo servido no coincide con esta carpeta: ' + name)
        if 'no-store' not in headers.get('Cache-Control', ''):
            raise RuntimeError('Falta el control de cache: ' + name)
        hashes[name] = hashlib.sha256(expected).hexdigest()
    session = json.loads(request(port, '/api/session')[0])
    if session.get('token') != lab.TOKEN or session.get('instance') != lab.INSTANCE:
        raise RuntimeError('La sesion de exportacion no pertenece a esta instancia.')
    return hashes, session['token']

def verify_ppt(port, token):
    sample = {'selection': {'label': 'Prueba version 4', 'year': 2025, 'cut': 52},
              'kpis': {'n': 7, 'incidence': 2, 'incidence_u1': 12, 'municipality_count': 1},
              'annual': [{'year': 2024, 'n': 3}, {'year': 2025, 'n': 7}],
              'findings': [], 'source': 'Prueba con datos sinteticos'}
    data, _ = request(port, '/api/tosferina/pptx', 'POST', sample, token)
    with ZipFile(io.BytesIO(data)) as z:
        if z.testzip() is not None or 'ppt/embeddings/tosferina_datos.xlsx' not in z.namelist():
            raise RuntimeError('La exportacion PowerPoint no supero la comprobacion.')

def main(argv=None):
    parser = argparse.ArgumentParser(description='Iniciador independiente Silvana + Compis v4')
    parser.add_argument('--port', type=int, default=0, help='0 asigna un puerto libre para esta ejecucion')
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args(argv)
    if sys.version_info < (3, 11):
        raise RuntimeError('Se necesita Python 3.11 o posterior.')
    if not 0 <= args.port <= 65535:
        raise ValueError('Puerto no valido.')
    for name in CRITICAL:
        if not (ROOT / name).is_file():
            raise RuntimeError('Falta ' + name + '. Extrae la carpeta completa de la version 4.')
    lab = load_backend()
    try:
        srv = lab.LocalHTTPServer(('127.0.0.1', args.port), lab.Handler)
    except OSError as exc:
        if not args.port:
            raise
        log('Puerto solicitado no disponible; se asigna otro: ' + str(exc))
        print('Puerto solicitado ocupado o no disponible; usando uno libre.', flush=True)
        srv = lab.LocalHTTPServer(('127.0.0.1', 0), lab.Handler)
    port = srv.server_port
    url = f'http://127.0.0.1:{port}/index.html?version=4&sesion={lab.INSTANCE}'
    worker = threading.Thread(target=srv.serve_forever, daemon=True)
    worker.start()
    try:
        hashes, token = verify_http(lab, port)
        state = {'version': '4', 'url': url, 'port': port, 'pid': os.getpid(),
                 'root': str(ROOT), 'instance': lab.INSTANCE, 'verified_files': hashes}
        LOGS.mkdir(exist_ok=True)
        (LOGS / 'ultima_sesion_v4.json').write_text(json.dumps(state, indent=2), encoding='utf-8')
        log('Carpeta e index verificados: ' + str(ROOT) + ' | ' + url)
        if args.self_test:
            verify_ppt(port, token)
            print('PRUEBA OK: index, estilos, canal interactivo, O/E y PowerPoint por HTTP.', flush=True)
            return
        print('\nSILVANA + COMPIS | VERSION 4\n', flush=True)
        print('Carpeta: ' + str(ROOT), flush=True)
        print('Index y archivos del canal: verificados contra esta carpeta.', flush=True)
        print('\nTABLERO LISTO: ' + url, flush=True)
        print('\nManten esta ventana abierta. Para terminar: Ctrl+C.\n', flush=True)
        if not args.no_browser:
            try:
                if not webbrowser.open(url, new=2):
                    print('Copia la direccion anterior en el navegador.', flush=True)
            except Exception as exc:
                log('Navegador: ' + str(exc))
                print('Copia la direccion anterior en el navegador.', flush=True)
        while worker.is_alive():
            worker.join(timeout=0.5)
    except KeyboardInterrupt:
        print('\nLaboratorio detenido.', flush=True)
    finally:
        srv.shutdown()
        srv.server_close()
        worker.join(timeout=3)

if __name__ == '__main__':
    try:
        main()
    except Exception:
        detail = traceback.format_exc()
        log(detail)
        print('\nNo se pudo iniciar la version 4:\n' + detail, flush=True)
        print('Comparte logs/arranque_v4.txt para revisar el error.', flush=True)
        sys.exit(1)
