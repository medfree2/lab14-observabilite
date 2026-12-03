<?php
namespace App\Http\Middleware;
use App\Services\PrometheusMetrics;
use Closure;
use Illuminate\Support\Facades\Log;
class ObserveRequests {
 public function handle($request,Closure $next){
  if($request->is('metrics'))return $next($request);
  $start=hrtime(true);$status=500;
  try {$response=$next($request);$status=$response->getStatusCode();return $response;}
  finally {$route=$request->route()?->uri()??'non_trouve';$duration=(hrtime(true)-$start)/1e9;
   app(PrometheusMetrics::class)->record($request->method(),$route,$status,$duration,(float)$request->attributes->get('sql_seconds',0));
   Log::channel('observability')->info('requete_http',['application'=>'laravel','method'=>$request->method(),'route'=>$route,'status'=>$status,'duration_ms'=>$duration*1000]);
  }
 }
}
