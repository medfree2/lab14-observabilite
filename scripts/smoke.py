import json,os,urllib.request,urllib.error
from pathlib import Path
records=[]
for name,port in [('spring',8080),('express',3000),('laravel',8000)]:
 def call(method,path,body=None,status=200):
  req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if body is None else json.dumps(body).encode(),headers={'Accept':'application/json','Content-Type':'application/json','Authorization':'Bearer '+os.environ['API_KEY']},method=method)
  try:
   with urllib.request.urlopen(req,timeout=30) as r:code=r.status;raw=r.read().decode()
  except urllib.error.HTTPError as e:code=e.code;raw=e.read().decode()
  assert code==status,(name,method,path,code,raw)
  records.append({'api':name,'method':method,'path':path,'status':code,'response':json.loads(raw) if raw else None})
  return json.loads(raw) if raw else None
 call('GET','/api/health');id=call('POST','/api/products',{'name':'Vérification HTTP','price':12.34},201)['id'];call('GET',f'/api/products/{id}');call('PATCH',f'/api/products/{id}/price',{'price':20});call('DELETE',f'/api/products/{id}',status=204);call('GET',f'/api/products/{id}',status=404)
Path('results').mkdir(exist_ok=True);Path('results/http-smoke.json').write_text(json.dumps(records,ensure_ascii=False,indent=2));print('18 requêtes HTTP réelles vérifiées sur les trois API.')
