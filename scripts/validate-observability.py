"""Exécute et vérifie les incidents uniquement sur le Compose du laboratoire."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request, urllib.error, urllib.parse, json, time, os, uuid, subprocess
OUT=Path('results/observability');OUT.mkdir(parents=True,exist_ok=True)
KEY=os.environ['API_KEY']
def request(url,headers=None,expected=200):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {}),timeout=15) as r:
            status=r.status;body=r.read().decode()
    except urllib.error.HTTPError as e:status=e.code;body=e.read().decode()
    assert status==expected,(url,status,body[:200])
    return body
def get(url):return json.loads(request(url))
def save(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
def wait(fn,seconds=150):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            value=fn()
            if value:return value
        except (AssertionError,urllib.error.URLError,TimeoutError,KeyError,ValueError):pass
        time.sleep(3)
    raise AssertionError('Délai dépassé pour '+fn.__name__)
def query(expr):return get('http://127.0.0.1:9090/api/v1/query?'+urllib.parse.urlencode({'query':expr}))['data']['result']
def active(name):return [a for a in get('http://127.0.0.1:9090/api/v1/alerts')['data']['alerts'] if a['labels']['alertname']==name and a['state']=='firing']
def main():
    auth={'Authorization':'Bearer '+KEY}
    wait(lambda:get('http://127.0.0.1:3000/api/health').get('database')=='ok')
    for base,path in [('http://127.0.0.1:8080','/actuator/prometheus'),('http://127.0.0.1:3001','/metrics'),('http://127.0.0.1:8000','/metrics')]:
        for _ in range(5):request(base+'/api/products',auth)
        body=request(base+path);assert 'http_' in body
    wait(lambda:len(query('up{job=~"spring|express|laravel"} == 1'))==3)
    save('01-cibles-disponibles.json',get('http://127.0.0.1:9090/api/v1/targets'))
    print('Trois cibles Prometheus disponibles.',flush=True)
    # Injection d'un traceparent valide et échantillonné, propagé de Node à Spring.
    trace=uuid.uuid4().hex
    request('http://127.0.0.1:3001/api/lab/chain',auth|{'traceparent':'00-'+trace+'-0123456789abcdef-01'})
    def trace_complete():
        payload=get('http://127.0.0.1:3200/api/traces/'+trace)
        text=json.dumps(payload)
        return payload if 'express-backend-api' in text and 'spring-backend-api' in text else None
    save('02-trace-distribuee.json',wait(trace_complete))
    print('Trace Node vers Spring retrouvée dans Tempo.',flush=True)
    capture('initial',trace)
    # Charge ouverte : les départs sont espacés de 10 ms, et le débit réalisé est mesuré.
    duration=int(os.environ.get('LOAD_SECONDS','60'));start=time.monotonic();futures=[]
    with ThreadPoolExecutor(max_workers=40) as executor:
        for i in range(duration*100):
            delay=start+i/100-time.monotonic()
            if delay>0:time.sleep(delay)
            futures.append(executor.submit(request,'http://127.0.0.1:3001/api/products',auth))
        for future in futures:future.result()
    elapsed=time.monotonic()-start
    save('03-charge-100rps.json',{'requests':len(futures),'seconds':elapsed,'achieved_rps':len(futures)/elapsed,'errors':0})
    assert len(futures)/elapsed>=90,'Le débit réalisé est inférieur à 90 req/s'
    print('Charge réelle :',len(futures)/elapsed,'requêtes/s.',flush=True)
    time.sleep(8);save('04-mesures-charge.json',query('sum(rate(http_requests_total{application="express"}[1m]))'))
    capture('charge',trace)
    if os.environ.get('CAPTURE_PAUSE')=='1':input('Capture Windows : dashboard Grafana après charge. Entrée pour continuer...')
    # Les 500 sont volontaires. Les notifications restent dans le récepteur local.
    # Plusieurs collectes doivent observer une progression du compteur 500.
    # Un unique pic avant la première collecte ne permet pas de calculer rate().
    for i in range(120):
        request('http://127.0.0.1:8080/api/lab/error',auth,500)
        time.sleep(.5)
        if i>=70 and i%10==0 and active('ErreursHTTP5xx'):break
    save('diagnostic-alertes.json',get('http://127.0.0.1:9090/api/v1/alerts'))
    save('05-alerte-5xx.json',wait(lambda:active('ErreursHTTP5xx')))
    print('Alerte 5xx déclenchée.',flush=True)
    def error_logs():
        data=get('http://127.0.0.1:3100/loki/api/v1/query_range?'+urllib.parse.urlencode({'query':'{application="spring"} | json | status = 500','limit':'10'}))
        return data if data.get('data',{}).get('result') else None
    save('06-logs-erreur-loki.json',wait(error_logs))
    labels=get('http://127.0.0.1:3100/loki/api/v1/label/application/values')['data']
    assert set(['spring','express','laravel']).issubset(labels),labels
    capture('logs-trace',trace)
    subprocess.run(['docker','compose','stop','laravel-api'],check=True)
    try:
        save('07-alerte-indisponibilite.json',wait(lambda:active('BackendIndisponible')))
        def notified():
            messages=get('http://127.0.0.1:8085/')
            names={a['labels']['alertname'] for m in messages for a in m.get('alerts',[]) if a.get('status')=='firing'}
            return messages if {'BackendIndisponible','ErreursHTTP5xx'}.issubset(names) else None
        save('08-notifications-locales.json',wait(notified))
        capture('alertes',trace)
        if os.environ.get('CAPTURE_PAUSE')=='1':input('Captures Windows : alertes, logs Loki et trace Tempo. Entrée pour rétablir Laravel...')
    finally:subprocess.run(['docker','compose','start','laravel-api'],check=True)
    wait(lambda:len(query('up{job="laravel"} == 1'))==1)
    save('09-retablissement.json',query('up{job=~"spring|express|laravel"}'))
    save('bilan.json',{'success':True,'trace_id':trace,'load_requests':len(futures),'scenarios':['3 cibles UP','charge 100 req/s','trace Node vers Spring','500 Spring','logs des 3 API dans Loki','2 alertes firing','notifications locales','Laravel rétabli']})
    print('Scénarios d’observabilité vérifiés ; aucune capture n’est fabriquée.')
def capture(stage,trace):
    if os.environ.get('CAPTURE_RUNTIME')=='1':
        subprocess.run(['node','preuves/capture.cjs','monitor',stage,trace],check=True,timeout=180)
if __name__=='__main__':main()
