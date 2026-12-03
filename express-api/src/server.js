const mysql=require('mysql2/promise');
const {createApp}=require('./app');
const pool=mysql.createPool({host:process.env.DB_HOST||'127.0.0.1',port:Number(process.env.DB_PORT||3306),user:process.env.DB_USERNAME||'lab_user',password:process.env.DB_PASSWORD,database:process.env.DB_DATABASE||'products_db',connectionLimit:10,decimalNumbers:true});
const server=createApp(pool,process.env.API_KEY).listen(3000,'0.0.0.0',()=>console.log('API Express prête sur 3000'));
process.on('SIGTERM',()=>server.close(()=>pool.end().finally(()=>process.exit(0))));
