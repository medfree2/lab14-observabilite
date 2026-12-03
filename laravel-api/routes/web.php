<?php

use Illuminate\Support\Facades\Route;

Route::get('/', function () {
    return view('welcome');
});

Route::get('/metrics',fn()=>response(app(\App\Services\PrometheusMetrics::class)->render(),200)->header('Content-Type','text/plain; version=0.0.4; charset=utf-8'));
