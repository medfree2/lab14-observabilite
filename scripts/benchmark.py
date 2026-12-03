"""Mesures réelles JMeter ; aucune valeur synthétique n'est utilisée."""
import argparse,csv,json,os,subprocess,time,threading,tempfile,statistics,platform
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--framework',choices=['spring','express','laravel'],required=True);parser.add_argument('--users',type=int,choices=[10,50,100,200],required=True);parser.add_argument('--duration',type=int);parser.add_argument('--repetition',type=int,default=1);parser.add_argument('--jmeter',required=True);args=parser.parse_args()
profiles={10:(60,5),50:(120,10),100:(180,15),200:(240,20)};duration,ramp=profiles[args.users];duration=args.duration or duration;ramp=min(ramp,max(1,duration//3));out=Path('results/benchmarks')/f'{args.framework}-{args.users}-r{args.repetition}';out.mkdir(parents=True,exist_ok=True)
port={'spring':8080,'express':3000,'laravel':8000}[args.framework];services={'spring':['spring-api'],'express':['express-api'],'laravel':['laravel-api','laravel-php']}[args.framework]
env={**os.environ,'CONFIRM_RESET':'products_db'}
# Le fichier temporaire évite de placer la clé dans les arguments de JMeter ou les rapports.
with tempfile.NamedTemporaryFile('w',suffix='.properties',delete=False) as secret:
 secret.write('api_key='+os.environ['API_KEY']+'\n');properties=secret.name
os.chmod(properties,0o600)
summary=[]
def percentile(values,p):return sorted(values)[max(0,__import__('math').ceil(p*len(values))-1)]
def metric_bytes(s):
 s=s.split('/')[0].strip();import re
 m=re.match(r'([0-9.]+)\s*([KMGT]?i?B)',s);units={'B':1,'kB':1000,'KB':1000,'MB':1e6,'GB':1e9,'KiB':1024,'MiB':1024**2,'GiB':1024**3}
 return float(m[1])*units.get(m[2],1)/1024**2 if m else None
try:
 for scenario in ['read','crud']:
  subprocess.run(['bash','scripts/reset_db.sh'],env=env,check=True)
  # Même préchauffage pour chaque service, avant le chronométrage.
  import urllib.request
  for _ in range(30):
   with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/api/products',headers={'Authorization':'Bearer '+os.environ['API_KEY']}),timeout=30) as r:r.read()
  stop=threading.Event();resource_rows=[]
  def collect():
   while not stop.is_set():
    r=subprocess.run(['docker','compose','ps','-q',*services],text=True,capture_output=True,check=True);ids=r.stdout.split()
    if ids:
     sample=subprocess.run(['docker','stats','--no-stream','--format','{{json .}}',*ids],text=True,capture_output=True,check=True)
     for line in sample.stdout.splitlines():
      v=json.loads(line);resource_rows.append({'timestamp':time.time(),'container':v['Name'],'cpu_percent':float(v['CPUPerc'].strip('%')),'memory_mib':metric_bytes(v['MemUsage'])})
    stop.wait(1)
  monitor=threading.Thread(target=collect,daemon=True);monitor.start()
  jtl=out/f'{scenario}.jtl';jtl.unlink(missing_ok=True)
  cmd=[args.jmeter,'-n','-t',f'jmeter/{scenario}.jmx','-q',properties,f'-Jusers={args.users}',f'-Jduration={duration}',f'-Jramp={ramp}',f'-Jport={port}','-Jjmeter.save.saveservice.output_format=csv','-Jjmeter.save.saveservice.print_field_names=true','-l',str(jtl),'-j',str(out/f'{scenario}-jmeter.log')]
  try:
   with (out/f'{scenario}-console.txt').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=duration+180)
  finally:stop.set();monitor.join(timeout=10)
  (out/f'{scenario}-resources.json').write_text(json.dumps(resource_rows,indent=2))
  rows=list(csv.DictReader(jtl.open()));assert rows,'JMeter ne contient aucun échantillon'
  elapsed=[int(r['elapsed']) for r in rows];errors=sum(r['success'].lower()!='true' for r in rows);seconds=(max(int(r['timeStamp'])+int(r['elapsed']) for r in rows)-min(int(r['timeStamp']) for r in rows))/1000
  # On agrège FPM + nginx pour Laravel ; les limites et cette asymétrie sont documentées.
  groups={}
  for r in resource_rows:groups.setdefault(round(r['timestamp']),[]).append(r)
  cpus=[sum(r['cpu_percent'] for r in rs) for rs in groups.values()];mems=[sum(r['memory_mib'] or 0 for r in rs) for rs in groups.values()]
  result={'framework':args.framework,'users':args.users,'scenario':scenario,'repetition':args.repetition,'configured_duration_s':duration,'samples':len(rows),'errors':errors,'error_percent':errors/len(rows)*100,'average_ms':statistics.mean(elapsed),'p95_ms':percentile(elapsed,.95),'throughput_req_s':len(rows)/seconds,'cpu_mean_percent':statistics.mean(cpus) if cpus else None,'memory_max_mib':max(mems) if mems else None,'profile':'complet' if duration==profiles[args.users][0] else 'court'}
  summary.append(result);print(json.dumps(result),flush=True)
 (out/'summary.json').write_text(json.dumps(summary,indent=2));(out/'environment.json').write_text(json.dumps({'platform':platform.platform(),'cpu_count':os.cpu_count(),'commit':os.environ.get('GITHUB_SHA'),'limits':'API: 0.5 CPU / 512 MiB ; Laravel FPM 448 MiB + nginx 64 MiB, nginx +0.1 CPU','jmeter':'5.6.3','sampling_interval_s':1},indent=2))
finally:Path(properties).unlink(missing_ok=True)
if any(r['errors'] for r in summary):raise SystemExit('Échecs HTTP détectés : consulter les JTL ; ne pas masquer ces erreurs.')
