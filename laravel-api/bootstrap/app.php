<?php

use Illuminate\Database\QueryException;
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Request;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        $middleware->append(\App\Http\Middleware\ObserveRequests::class);
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        $exceptions->shouldRenderJsonWhen(fn ($request, $e) => $request->is('api/*') || $request->expectsJson());
        $exceptions->render(function (QueryException $e, Request $request) {
            if ($request->is('api/*')) {
                if (($e->errorInfo[1] ?? null) === 1451 || str_contains($e->getMessage(), 'FOREIGN KEY constraint failed')) {
                    return response()->json(['message' => 'Cette ressource est utilisée par une commande.'], 409);
                }

                return response()->json(['message' => 'Erreur interne de base de données.'], 500);
            }
        });
    })->create();
