<?php

namespace App\OpenApi;

use OpenApi\Attributes as OA;

#[OA\Info(title: 'API Produits — Laravel', version: '1.0.0')]
#[OA\SecurityScheme(securityScheme: 'apiKey', type: 'http', scheme: 'bearer')]
#[OA\Schema(schema: 'ProductInput', required: ['name', 'price'], properties: [new OA\Property(property: 'name', type: 'string', maxLength: 255), new OA\Property(property: 'price', type: 'number', minimum: 0, maximum: 99999999.99)])]
#[OA\Schema(schema: 'Product', required: ['id', 'name', 'price'], properties: [new OA\Property(property: 'id', type: 'integer'), new OA\Property(property: 'name', type: 'string'), new OA\Property(property: 'price', type: 'number')])]
class ApiDocumentation {}
