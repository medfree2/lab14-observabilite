<?php

namespace App\Providers;

use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void {}

    public function boot(): void {
        \Illuminate\Support\Facades\DB::listen(function ($event) {
            if (app()->bound('request')) { $request=request();$request->attributes->set('sql_seconds',(float)$request->attributes->get('sql_seconds',0)+$event->time/1000); }
        });
    }
}
