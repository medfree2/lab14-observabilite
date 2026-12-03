<?php
namespace App\Services;
class PrometheusMetrics {
 private function file(): string { return storage_path('framework/cache/observability.json'); }
 public function record(string $method,string $route,int $status,float $seconds,float $sql): void {
  $file=fopen($this->file(),'c+');if(!$file)throw new \RuntimeException('Stockage des métriques indisponible');
  try {flock($file,LOCK_EX);$state=json_decode(stream_get_contents($file),true)?:[];
   $key=json_encode([$method,$route,(string)$status]);$row=$state[$key]??['count'=>0,'sum'=>0,'sql_sum'=>0,'sql_count'=>0,'buckets'=>array_fill(0,10,0)];
   $row['count']++;$row['sum']+=$seconds;$row['sql_sum']+=$sql;$row['sql_count']++;
   foreach([.005,.01,.025,.05,.1,.25,.5,1,2,5] as $i=>$bound)if($seconds<=$bound)$row['buckets'][$i]++;
   $state[$key]=$row;rewind($file);ftruncate($file,0);fwrite($file,json_encode($state,JSON_THROW_ON_ERROR));fflush($file);
  } finally {flock($file,LOCK_UN);fclose($file);}
 }
 public function render(): string {
  $file=fopen($this->file(),'c+');flock($file,LOCK_SH);$state=json_decode(stream_get_contents($file),true)?:[];flock($file,LOCK_UN);fclose($file);
  $out="# HELP http_requests_total Requetes HTTP terminees\n# TYPE http_requests_total counter\n# HELP http_request_duration_seconds Duree HTTP\n# TYPE http_request_duration_seconds histogram\n# HELP sql_query_duration_seconds Temps SQL par requete HTTP\n# TYPE sql_query_duration_seconds summary\n";
  foreach($state as $key=>$row){[$method,$route,$status]=json_decode($key,true);$labels='application="laravel",method="'.$method.'",route="'.addcslashes($route,"\\\"\n").'",status="'.$status.'"';
   $out.="http_requests_total{{$labels}} {$row['count']}\nhttp_request_duration_seconds_sum{{$labels}} {$row['sum']}\nhttp_request_duration_seconds_count{{$labels}} {$row['count']}\n";
   foreach([.005,.01,.025,.05,.1,.25,.5,1,2,5] as $i=>$bound)$out.="http_request_duration_seconds_bucket{{$labels},le=\"$bound\"} {$row['buckets'][$i]}\n";
   $out.="http_request_duration_seconds_bucket{{$labels},le=\"+Inf\"} {$row['count']}\nsql_query_duration_seconds_sum{{$labels}} {$row['sql_sum']}\nsql_query_duration_seconds_count{{$labels}} {$row['sql_count']}\n";
  }return $out;
 }
}
