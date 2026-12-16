from pathlib import Path
import argparse,json
from src.importer import export_aggregate
from src.models import benchmark
from src.report_builder import build_report
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    p=argparse.ArgumentParser(description='Comandos reproducibles del laboratorio');sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('importar');a.add_argument('excel');a.add_argument('--territorio',default='COL');a.add_argument('--salida',default=str(ROOT/'exports/importacion'))
    sub.add_parser('modelo');r=sub.add_parser('informe');r.add_argument('json');r.add_argument('--salida',default=str(ROOT/'exports/informe.docx'))
    args=p.parse_args()
    if args.command=='importar':result=export_aggregate(args.excel,args.salida,args.territorio);print(json.dumps({k:result[k] for k in ['audit','sha256','unit','warnings']},ensure_ascii=False,indent=2))
    elif args.command=='modelo':metrics,_=benchmark(ROOT/'data/examples/clima_sintetico.csv',ROOT/'exports/modelo');print(json.dumps(metrics,ensure_ascii=False,indent=2))
    elif args.command=='informe':Path(args.salida).write_bytes(build_report(json.loads(Path(args.json).read_text(encoding='utf-8'))));print(args.salida)
