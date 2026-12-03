const client=require('prom-client');
const pino=require('pino');
const fs=require('node:fs');
const path=require('node:path');
const {context,trace}=require('@opentelemetry/api');
function observe(app,db){
 const registry=new client.Registry();registry.setDefaultLabels({application:'express'});
 client.collectDefaultMetrics({register:registry});
 const requests=new client.Counter({name:'http_requests_total',help:'Requêtes HTTP terminées',labelNames:['method','route','status'],registers:[registry]});
 const duration=new client.Histogram({name:'http_request_duration_seconds',help:'Durée HTTP en secondes',labelNames:['method','route','status'],buckets:[.005,.01,.025,.05,.1,.25,.5,1,2,5],registers:[registry]});
 const sql=new client.Histogram({name:'sql_query_duration_seconds',help:'Durée des appels SQL sans texte de requête',labelNames:['operation'],buckets:[.001,.005,.01,.025,.05,.1,.25,.5,1],registers:[registry]});
 const streams=[{stream:process.stdout}];
 if(process.env.LOG_FILE){fs.mkdirSync(path.dirname(process.env.LOG_FILE),{recursive:true});streams.push({stream:pino.destination({dest:process.env.LOG_FILE,sync:false})});}
 const logger=pino({base:{application:'express'},timestamp:pino.stdTimeFunctions.isoTime},pino.multistream(streams));
 const wrapped={};for(const method of ['query','execute'])wrapped[method]=async(...args)=>{const stop=sql.startTimer({operation:method});try{return await db[method](...args);}finally{stop();}};
 app.use((req,res,next)=>{const start=process.hrtime.bigint();const span=trace.getSpan(context.active());const traceId=span?.spanContext().traceId;
  res.on('finish',()=>{if(req.path==='/metrics')return;const route=req.route?.path||'non_trouve';const labels={method:req.method,route:String(route),status:String(res.statusCode)};requests.inc(labels);const seconds=Number(process.hrtime.bigint()-start)/1e9;duration.observe(labels,seconds);logger.info({...labels,duration_ms:seconds*1000,trace_id:traceId},'requete_http');});next();});
 app.get('/metrics',async(_req,res)=>{res.type(registry.contentType);res.send(await registry.metrics());});
 return wrapped;
}
module.exports={observe};
