<?php

use App\Http\Controllers\Api\ProductController;
use App\Http\Middleware\ApiKey;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Route;

Route::get('health', function () {
    DB::select('SELECT 1');

    return ['status' => 'ok'];
});
Route::middleware(ApiKey::class)->group(function () {
    Route::apiResource('products', ProductController::class)->except('update');
    Route::put('products/{product}', [ProductController::class, 'update']);
    Route::patch('products/{product}/price', [ProductController::class, 'price']);
});
