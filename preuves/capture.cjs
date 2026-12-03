// Captures natives de Chromium sur les services réellement démarrés.
// Aucun contenu de page ni résultat HTTP n'est simulé pour produire une image.
const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const assert=require('node:assert/strict');
const lab=process.env.LAB_NUMBER||'14';
const out=path.resolve('results/captures');fs.mkdirSync(out,{recursive:true});
const metaFile=path.join(out,'provenance-'+(process.argv[3]||process.env.FRAMEWORK||'api')+'.json');
const records=[];
let server;
async function shot(page,name,target){
 const file=`lab${lab}-${name}.jpg`;
 const object=target||page;
 const options={path:path.join(out,file),type:'jpeg',quality:80};if(!target)options.fullPage=lab!=='14';
 const screenshot=await object.screenshot(options);
 if(lab==='14'&&['02','03','05'].includes(name))assert.ok(screenshot.length>35000,'Capture Grafana vide ou incomplète');
 records.push({file,url:page.url(),captured_at:new Date().toISOString(),browser:'Chromium',environment:'Docker et GitHub Actions',commit:process.env.GITHUB_SHA});
 fs.writeFileSync(metaFile,JSON.stringify(records,null,2));
 console.log('Capture réelle enregistrée : '+file);
}
async function serveReports(){
 server=spawn('python3',['-m','http.server','8765','--bind','127.0.0.1','--directory','results/reports'],{stdio:'ignore'});
 for(let i=0;i<50;i++){try{const r=await fetch('http://127.0.0.1:8765/');if(r.ok)return;}catch{}await new Promise(r=>setTimeout(r,100));}
 throw Error('Serveur des rapports indisponible');
}
async function api(browser){
 const context=await browser.newContext({viewport:{width:1440,height:1080}});
 // La clé reste dans les requêtes réseau locales. Elle n'est pas ajoutée au bloc cURL affiché.
 await context.route('**/*',route=>{
  const req=route.request(),u=new URL(req.url());
  if(['127.0.0.1','localhost'].includes(u.hostname)&&['8080','3000','8000'].includes(u.port)&&u.pathname.startsWith('/api/products')){
   return route.continue({headers:{...req.headers(),authorization:'Bearer '+process.env.API_KEY}});
  }
  return route.continue();
 });
 const stacks=[['spring','http://localhost:8080/swagger-ui/index.html'],['express','http://localhost:3000/api-docs'],['laravel','http://localhost:8000/api/documentation']];
 let index=1;
 for(const [name,url] of stacks){
  const page=await context.newPage();await page.goto(url,{waitUntil:'domcontentloaded'});
  await page.locator('.swagger-ui').waitFor({timeout:60000});
  for(const method of ['get','post']){
   const operation=page.locator('.opblock-'+method).filter({has:page.locator('.opblock-summary-path[data-path="/api/products"]')}).first();
   await operation.locator('.opblock-summary').click();
   await operation.getByRole('button',{name:'Try it out',exact:true}).click();
   if(method==='post')await operation.locator('textarea').first().fill(JSON.stringify({name:'Capture réelle — Lab '+lab+' '+name,price:42.5}));
   const pending=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/products'&&r.request().method()===method.toUpperCase(),{timeout:45000});
   await operation.getByRole('button',{name:'Execute',exact:true}).click();
   const response=await pending;assert.equal(response.status(),method==='get'?200:201);
   const data=await response.json();assert.ok(method==='get'?Array.isArray(data):Number(data.id)>0);
   await operation.locator('.live-responses-table').waitFor({timeout:30000});
   assert.ok(!(await operation.innerText()).includes(process.env.API_KEY),'La clé ne doit pas être visible');
   await shot(page,String(index++).padStart(2,'0'),operation);
  }
  await page.close();
 }
 if(lab==='13'){
  await serveReports();const page=await context.newPage();await page.goto('http://127.0.0.1:8765/jest/jest-report.html');
  await page.getByText(/Jest/).first().waitFor();await shot(page,'07');
 }
 await context.close();
}
async function jmeter(browser){
 await serveReports();const framework=process.env.FRAMEWORK;const offset={spring:0,express:2,laravel:4}[framework];
 assert.notEqual(offset,undefined);
 const page=await browser.newPage({viewport:{width:1440,height:1080}});
 for(const [i,scenario] of ['read','crud'].entries()){
  await page.goto(`http://127.0.0.1:8765/${framework}-${scenario}/index.html`);
  await page.getByText('Statistics',{exact:true}).first().waitFor({timeout:30000});
  await page.locator('#statisticsTable').waitFor({timeout:30000});
  await shot(page,String(offset+i+1).padStart(2,'0'));
 }
}
async function login(context){
 const page=await context.newPage();await page.goto('http://127.0.0.1:3000/login');
 if(page.url().includes('/login')){
  await page.locator('input[name="user"]').fill('admin');
  await page.locator('input[name="password"]').fill(process.env.GRAFANA_PASSWORD);
  await page.getByRole('button',{name:/Log in|Sign in/}).click();
  await page.waitForURL(u=>!u.pathname.includes('/login'),{timeout:45000});
 }
 return page;
}
async function dashboard(page,uid){
 await page.goto('http://127.0.0.1:3000/d/'+uid+'/observabilite?from=now-15m&to=now&refresh=off');
 await page.getByText(uid==='backend-journaux'?'Erreurs Spring après incident':'Disponibilité des trois API',{exact:true}).first().waitFor({timeout:60000});
 // Les panneaux interrogent les sources réelles puis rendent leurs graphiques.
 if(uid==='backend-observabilite')await page.locator('canvas').first().waitFor({timeout:60000});
 await page.waitForTimeout(1500);
 await page.getByText(uid==='backend-journaux'?'Erreurs Spring après incident':'Disponibilité des trois API',{exact:true}).first().waitFor({timeout:60000});
}
async function monitor(browser){
 const stage=process.argv[3],trace=process.argv[4];
 const context=await browser.newContext({viewport:{width:1440,height:1080}});
 if(stage==='initial'){
  const page=await context.newPage();await page.goto('http://127.0.0.1:9090/targets');await page.getByText('spring',{exact:false}).first().waitFor();await shot(page,'01');
  const grafana=await login(context);await dashboard(grafana,'backend-observabilite');await shot(grafana,'02');
 }
 if(stage==='charge'){
  const grafana=await login(context);await dashboard(grafana,'backend-observabilite');await shot(grafana,'03');
 }
 if(stage==='logs-trace'){
  const grafana=await login(context);await dashboard(grafana,'backend-journaux');await shot(grafana,'05');
  const page=await context.newPage();const response=await page.goto('http://127.0.0.1:3200/api/traces/'+trace);assert.equal(response.status(),200);
  assert.ok((await page.locator('body').innerText()).includes('express-backend-api'));await shot(page,'06');
 }
 if(stage==='alertes'){
  const page=await context.newPage();await page.goto('http://127.0.0.1:9090/alerts');await page.getByText('BackendIndisponible',{exact:false}).first().waitFor();
  await page.getByText('ErreursHTTP5xx',{exact:false}).first().waitFor();await shot(page,'04');
 }
 await context.close();
}
(async()=>{const browser=await chromium.launch({headless:true});try{
 const mode=process.argv[2]||'api';if(mode==='api')await api(browser);else if(mode==='jmeter')await jmeter(browser);else if(mode==='monitor')await monitor(browser);else throw Error('Mode inconnu');
}finally{await browser.close();server?.kill();}})().catch(e=>{console.error(e);process.exitCode=1;});
