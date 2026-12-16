"""Contrato y agregación local de tosferina. No exporta filas individuales."""
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime,date
from zipfile import ZipFile
from lxml import etree as ET
from openpyxl import load_workbook
import json,hashlib,re,csv,math

AGE_GROUPS=['<1','1-4','5-9','10-14','15-19','20-39','40-59','60+','Sin edad']
FIELDS=['n','deaths','death_known','hospital','hospital_known','male','female','indigenous','subsidized','rural','lab','clinical','nexus','delay_n','delay_sum','delay_le2','delay_invalid','consult_n','consult_sum']
def text(v):return '' if v is None else str(v).strip()
def number(v):
    try:return float(v)
    except (ValueError,TypeError):return None
def code(v,width):
    s=text(v)
    if s.endswith('.0'):s=s[:-2]
    return s.zfill(width) if s.isdigit() and len(s)<=width else None
def day(v):
    if isinstance(v,datetime):return v.date()
    if isinstance(v,date):return v
    if not v:return None
    # Exportaciones en español: '16/06/2025 12:00:00 a. m.'.
    # Solo se emplea la fecha: no se infieren horas de estos extractos.
    match=re.match(r'^(\d{1,2}/\d{1,2}/\d{4})\b',str(v).strip())
    if match:
        try:return datetime.strptime(match.group(1),'%d/%m/%Y').date()
        except ValueError:return None
    for fmt in ['%Y-%m-%d','%d/%m/%Y','%Y/%m/%d','%d-%m-%Y','%Y-%m-%d %H:%M:%S']:
        try:return datetime.strptime(str(v).strip(),fmt).date()
        except ValueError:pass
    return None
def age_group(age,unit):
    a=number(age);u=number(unit)
    if a is None or a<0:return 'Sin edad'
    factors={1:1,2:12,3:365.25,4:8766,5:525960}
    if u not in factors:return 'Sin edad'
    years=a/factors[u]
    if years>120:return 'Sin edad'
    return next(label for limit,label in [(1,'<1'),(5,'1-4'),(10,'5-9'),(15,'10-14'),(20,'15-19'),(40,'20-39'),(60,'40-59'),(121,'60+')] if years<limit)

def aggregate_cases(path):
    wb=load_workbook(path,read_only=True,data_only=True);ws=wb['Datos'] if 'Datos' in wb.sheetnames else wb.worksheets[0]
    iterator=ws.iter_rows(values_only=True);headers=[text(x) for x in next(iterator)]
    required={'ANO','SEMANA','COD_EVE','COD_PAIS_O','COD_DPTO_O','COD_MUN_O','EDAD','UNI_MED'}
    if not required.issubset(headers):raise ValueError('Faltan columnas: '+', '.join(sorted(required-set(headers))))
    if not any(h in headers for h in ['Estado_final_de_caso','nom_est_f_caso','AJUSTE']):raise ValueError('Falta clasificación final de caso.')
    counts=Counter();states=Counter();cells=defaultdict(lambda:Counter());seen=set();keyseen=set();names={};years=set();weekmax={}
    for vals in iterator:
        if all(v is None for v in vals):continue
        counts['rows_read']+=1;r=dict(zip(headers,vals));year=number(r.get('ANO'));week=number(r.get('SEMANA'))
        if number(r.get('COD_EVE'))!=800:counts['other_event']+=1;continue
        if year is None or week is None or year%1 or week%1 or not (1900<=year<=2100 and 1<=week<=53):counts['invalid_time']+=1;continue
        y,w=int(year),int(week);years.add(y);weekmax[y]=max(w,weekmax.get(y,0))
        # Una fila exacta repetida se cuenta una vez. Colisiones de clave se reportan.
        fingerprint=hashlib.sha256(repr(vals).encode('utf-8')).hexdigest()
        if fingerprint in seen:counts['exact_duplicates_removed']+=1;continue
        seen.add(fingerprint)
        key=(y,text(r.get('CONSECUTIVE')),text(r.get('COD_PRE')),text(r.get('COD_SUB')))
        if key in keyseen:counts['key_collisions']+=1
        keyseen.add(key)
        final=text(r.get('Estado_final_de_caso')).upper();label=text(r.get('nom_est_f_caso')).lower();adj=text(r.get('AJUSTE')).upper()
        # Prioridad: clasificación final disponible; AJUSTE es un movimiento, no siempre estado final.
        if final in ('3','4','5','6','D'):state=final
        elif 'confirmado' in label:state='3' if 'laboratorio' in label else '5' if 'nexo' in label else '4' if 'clínica' in label or 'clinica' in label else '?'
        else:state=adj if adj in ('3','4','5','6','D') else '?'
        states[state]+=1
        if state not in ('3','4','5'):counts['not_confirmed']+=1;continue
        counts['confirmed_all_origins']+=1
        country=code(r.get('COD_PAIS_O'),3)
        if country!='170':counts['foreign_or_unknown']+=1;continue
        counts['confirmed_colombia']+=1
        dp=code(r.get('COD_DPTO_O'),2);mu=code(r.get('COD_MUN_O'),3)
        if not dp or not mu:geo='SIN_CODIGO';counts['missing_municipality']+=1
        else:geo=dp+mu
        names[geo]={'name':text(r.get('Municipio_ocurrencia')) or geo,'department':text(r.get('Departamento_ocurrencia')) or (dp or 'Sin código'),'dp':dp or 'NA'}
        ag=age_group(r.get('EDAD'),r.get('UNI_MED'));v=cells[(y,w,geo,ag)];v['n']+=1
        cf=number(r.get('CON_FIN'));h=number(r.get('PAC_HOS'))
        v['deaths']+=cf==2;v['death_known']+=cf in (1,2);v['hospital']+=h==1;v['hospital_known']+=h in (1,2)
        sx=text(r.get('SEXO')).upper();v['male']+=sx=='M';v['female']+=sx=='F'
        v['indigenous']+=number(r.get('PER_ETN'))==1;v['subsidized']+=text(r.get('TIP_SS')).upper()=='S';v['rural']+=number(r.get('AREA')) in (2,3)
        v[{'3':'lab','4':'clinical','5':'nexus'}[state]]+=1
        fn,fc,fi=day(r.get('FEC_NOT')),day(r.get('FEC_CON')),day(r.get('INI_SIN'))
        if fn and fc:
            delay=(fn-fc).days
            if 0<=delay<=365:v['delay_n']+=1;v['delay_sum']+=delay;v['delay_le2']+=delay<=2
            else:v['delay_invalid']+=1
        if fc and fi:
            delay=(fc-fi).days
            if 0<=delay<=365:v['consult_n']+=1;v['consult_sum']+=delay
    wb.close()
    rows=[{'year':y,'week':w,'geo':g,'age':a,**{k:v[k] for k in FIELDS}} for (y,w,g,a),v in sorted(cells.items())]
    return {'schema_version':'1.0','years':sorted(years),'cells':rows,'names':names,'audit':{'file':Path(path).name,**dict(counts),'classification':dict(states),'max_week':weekmax,'all_rows_confirmed':bool(states) and set(states).issubset({'3','4','5'})},'source_columns':headers}

def read_population(path,years=None):
    """Lectura en flujo del PPED DANE: solo área Total, sin sumar áreas repetidas."""
    years=set(years or range(2019,2027));population=[];names={};seen=set();audit=Counter()
    path=Path(path)
    if path.suffix.lower()=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                y=int(r['year']);g=code(r['geo'],5)
                if not g or y not in years:continue
                vals={k:float(r[k]) for k in ['total','male','female','u1','u5']}
                if any(not math.isfinite(v) or v<0 for v in vals.values()):raise ValueError('Población negativa o no finita.')
                if vals['u1']>vals['u5'] or vals['u5']>vals['total'] or abs(vals['male']+vals['female']-vals['total'])>1:raise ValueError('Población incoherente por sexo o edad.')
                if (y,g) in seen:raise ValueError('Municipio-año duplicado en población.')
                seen.add((y,g));population.append({'year':y,'geo':g,**vals})
        return {'population':population,'names':names,'audit':{'file':path.name,'rows':len(population)}}
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with ZipFile(path) as z:
        strings=[]
        if 'xl/sharedStrings.xml' in z.namelist():
            with z.open('xl/sharedStrings.xml') as stream:
                for _,el in ET.iterparse(stream,events=('end',),tag='{'+ns['s']+'}si'):
                    strings.append(''.join(el.itertext()));el.clear()
        wb=ET.fromstring(z.read('xl/workbook.xml'));rels=ET.fromstring(z.read('xl/_rels/workbook.xml.rels'));links={r.get('Id'):r.get('Target') for r in rels}
        sheet=next((s for s in wb.findall('s:sheets/s:sheet',ns) if 'PobMunicipal' in s.get('name','')),None)
        if sheet is None:raise ValueError('No se encontró la hoja PobMunicipalxÁreaSexoEdad de DANE.')
        target=links[sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')];target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
        def value(c):
            v=c.find('s:v',ns);t=c.get('t');s=v.text if v is not None else ''
            if t=='s':return strings[int(s)] if s else ''
            if t=='inlineStr':return ''.join(c.find('s:is',ns).itertext())
            return s
        def idx(ref):
            n=0
            for c in re.match('[A-Z]+',ref)[0]:n=n*26+ord(c)-64
            return n
        with z.open(target) as stream:
            for _,row in ET.iterparse(stream,events=('end',),tag='{'+ns['s']+'}row'):
                rnum=int(row.get('r','0'))
                if rnum<10:row.clear();continue
                cells=row.findall('s:c',ns);head={re.match('[A-Z]+',c.get('r'))[0]:value(c) for c in cells if re.match('[A-Z]+',c.get('r'))[0] in ['A','B','C','D','E','F','G','H','I']}
                yy=number(head.get('E'))
                if yy and yy>max(years):row.clear();break # Serie ordenada por año en el archivo PPED.
                if yy is None or int(yy) not in years or head.get('F')!='Total':row.clear();continue
                y=int(yy);g=code(head.get('C'),5)
                if not g:row.clear();continue
                if (y,g) in seen:raise ValueError('DANE contiene más de una fila Total para municipio-año.')
                seen.add((y,g));ages={idx(c.get('r'))-212:float(value(c) or 0) for c in cells if 212<=idx(c.get('r'))<=312}
                vals={k:float(head.get(col) or 0) for k,col in [('total','G'),('male','H'),('female','I')]};vals['u1']=ages.get(0,0);vals['u5']=sum(ages.get(a,0) for a in range(5))
                groups={'<1':vals['u1'],'1-4':sum(ages.get(a,0) for a in range(1,5)),'5-9':sum(ages.get(a,0) for a in range(5,10)),'10-14':sum(ages.get(a,0) for a in range(10,15)),'15-19':sum(ages.get(a,0) for a in range(15,20)),'20-39':sum(ages.get(a,0) for a in range(20,40)),'40-59':sum(ages.get(a,0) for a in range(40,60)),'60+':sum(ages.get(a,0) for a in range(60,101))}
                if abs(sum(groups.values())-vals['total'])>.1:audit['age_sum_discrepancies']+=1
                population.append({'year':y,'geo':g,**vals,'ages':groups});names[g]={'name':head.get('D',g),'dp':head.get('A',g[:2]),'department':head.get('B','')}
                audit['rows']+=1;row.clear()
                while row.getprevious() is not None:del row.getparent()[0]
    return {'population':population,'names':names,'audit':{'file':path.name,**dict(audit),'area_filter':'Total','years':sorted(years)}}

def merge_case_files(paths):
    allcells=[];names={};audits=[];years=set();headers=set()
    for path in paths:
        item=aggregate_cases(path)
        if years.intersection(item['years']):raise ValueError('Dos archivos cubren el mismo año: seleccione una versión por año.')
        years.update(item['years']);allcells.extend(item['cells']);names.update(item['names']);audits.append(item['audit']);headers.update(item['source_columns'])
    return {'schema_version':'1.0','years':sorted(years),'cells':allcells,'names':names,'audits':audits,'source_columns':sorted(headers)}
