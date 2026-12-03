<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;

class ApiKey
{
    public function handle(Request $request, Closure $next)
    {
        $key = config('api.key');
        abort_unless(is_string($key) && strlen($key) >= 16, 503, 'Configuration API manquante');
        abort_unless(hash_equals('Bearer '.$key, (string) $request->header('Authorization')), 401, 'Authentification requise');

        return $next($request);
    }
}
