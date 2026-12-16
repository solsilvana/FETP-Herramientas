"""Servidor docente en loopback. No despliega, transmite ni registra datos individuales."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
import json,secrets,io,tempfile,webbrowser,argparse,socket,hashlib
from urllib.parse import urlparse,parse_qs,unquote
from src.report_builder import build_report
from src.importer import aggregate_xlsx
from src.tosferina_importer import aggregate_cases,read_population
from src.ppt_exporter import make_summary

ROOT=Path(__file__).resolve().parent
TOKEN=secrets.token_urlsafe(32)
INSTANCE=secrets.token_hex(8)
VERSION='4'

class LocalHTTPServer(ThreadingHTTPServer):
    # Windows: SO_REUSEADDR puede permitir varios listeners en el mismo puerto.
    # Cada proceso necesita una direccion exclusiva, para no mezclar versiones.
    allow_reuse_address=False
    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT),**kw)
    def log_message(self,*a):pass
    def end_headers(self):
        self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma','no-cache')
        self.send_header('Expires','0')
        self.send_header('X-Laboratorio-Version',VERSION)
        self.send_header('X-Laboratorio-Instancia',INSTANCE)
        super().end_headers()
    def send_head(self):
        # Una ruta localhost puede haber servido otra version anteriormente.
        # Nunca devolver 304 basado en fechas de archivos de una carpeta distinta.
        for header in ('If-Modified-Since','If-None-Match'):
            if header in self.headers:del self.headers[header]
        return super().send_head()
    def permitted(self):
        host=self.headers.get('Host','');port=self.server.server_port
        if host not in (f'127.0.0.1:{port}',f'localhost:{port}'):return False
        origin=self.headers.get('Origin')
        return not origin or origin in (f'http://127.0.0.1:{port}',f'http://localhost:{port}')
    def send_json(self,obj,status=200):
        data=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.permitted():return self.send_json({'error':'Origen no permitido.'},403)
        path=unquote(urlparse(self.path).path)
        if path=='/api/session':return self.send_json({'token':TOKEN,'version':VERSION,'instance':INSTANCE})
        if path=='/api/identity':return self.send_json({'version':VERSION,'instance':INSTANCE,'root':str(ROOT),'index_sha256':hashlib.sha256((ROOT/'index.html').read_bytes()).hexdigest()})
        if path.startswith('/data/raw') or path.startswith('/exports') or '..' in path:return self.send_json({'error':'Ruta no disponible.'},403)
        return super().do_GET()
    def list_directory(self,path):return self.send_json({'error':'Listado de carpetas deshabilitado.'},403)
    def do_POST(self):
        if not self.permitted() or not secrets.compare_digest(self.headers.get('X-Lab-Token',''),TOKEN):return self.send_json({'error':'Sesión local no válida. Recarga la página.'},403)
        path=urlparse(self.path);length=int(self.headers.get('Content-Length','0'))
        if length<=0 or length>256*1024*1024:return self.send_json({'error':'Tamaño inválido (máximo 256 MB).'},413)
        try:
            if path.path=='/api/report':
                if length>15_000_000:raise ValueError('Informe demasiado grande.')
                payload=json.loads(self.rfile.read(length));data=build_report(payload);self.send_response(200);self.send_header('Content-Type','application/vnd.openxmlformats-officedocument.wordprocessingml.document');self.send_header('Content-Disposition','attachment; filename="Informe.docx"');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            elif path.path=='/api/tosferina/pptx':
                if length>2_000_000:raise ValueError('Resumen demasiado grande.')
                payload=json.loads(self.rfile.read(length));data=make_summary(payload)
                self.send_response(200);self.send_header('Content-Type','application/vnd.openxmlformats-officedocument.presentationml.presentation');self.send_header('Content-Disposition','attachment; filename="Resumen_Tosferina.pptx"');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            elif path.path in ('/api/import','/api/tosferina/cases','/api/tosferina/population'):
                with tempfile.TemporaryDirectory(prefix='ia_salud_') as tmp:
                    source=Path(unquote(self.headers.get('X-Source-Name','entrada.xlsx'))).name
                    suffix='.csv' if path.path.endswith('/population') and source.lower().endswith('.csv') else '.xlsx'
                    file=Path(tmp)/('entrada'+suffix);remaining=length
                    with file.open('wb') as out:
                        while remaining:
                            block=self.rfile.read(min(1024*1024,remaining))
                            if not block:raise ValueError('Carga incompleta.')
                            out.write(block);remaining-=len(block)
                    if path.path=='/api/tosferina/cases':result=aggregate_cases(file)
                    elif path.path=='/api/tosferina/population':result=read_population(file)
                    else:result=aggregate_xlsx(file,territory=parse_qs(path.query).get('territory',['COL'])[0])
                    if 'audit' in result:result['audit']['file']=source
                    return self.send_json(result)
            else:return self.send_json({'error':'Ruta desconocida.'},404)
        except Exception as exc:return self.send_json({'error':str(exc)},400)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--port',type=int,default=0);ap.add_argument('--no-browser',action='store_true');args=ap.parse_args()
    srv=LocalHTTPServer(('127.0.0.1',args.port),Handler);url=f'http://127.0.0.1:{srv.server_port}/index.html?version=4&sesion={INSTANCE}';print('Laboratorio local: '+url+'\nPara detener: Ctrl+C. No cierre esta ventana mientras trabaja.')
    if not args.no_browser:webbrowser.open(url)
    try:srv.serve_forever()
    except KeyboardInterrupt:srv.server_close()
