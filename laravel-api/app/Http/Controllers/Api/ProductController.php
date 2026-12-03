<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\Product;
use Illuminate\Http\Request;
use OpenApi\Attributes as OA;

class ProductController extends Controller
{
    #[OA\Get(path: '/api/products', summary: 'Lister les produits', security: [['apiKey' => []]], responses: [new OA\Response(response: 200, description: 'Liste des produits', content: new OA\JsonContent(type: 'array', items: new OA\Items(ref: '#/components/schemas/Product'))), new OA\Response(response: 401, description: 'Clé absente ou invalide')])]
    public function index()
    {
        return response()->json(Product::orderBy('id')->get());
    }

    #[OA\Get(path: '/api/products/{id}', summary: 'Consulter un produit', security: [['apiKey' => []]], parameters: [new OA\Parameter(name: 'id', in: 'path', required: true, schema: new OA\Schema(type: 'integer'))], responses: [new OA\Response(response: 200, description: 'Produit', content: new OA\JsonContent(ref: '#/components/schemas/Product')), new OA\Response(response: 404, description: 'Produit introuvable'), new OA\Response(response: 401, description: 'Clé invalide')])]
    public function show(Product $product)
    {
        return response()->json($product);
    }

    #[OA\Post(path: '/api/products', summary: 'Créer un produit', security: [['apiKey' => []]], requestBody: new OA\RequestBody(required: true, content: new OA\JsonContent(ref: '#/components/schemas/ProductInput')), responses: [new OA\Response(response: 201, description: 'Produit créé', content: new OA\JsonContent(ref: '#/components/schemas/Product')), new OA\Response(response: 422, description: 'Validation échouée'), new OA\Response(response: 401, description: 'Clé invalide')])]
    public function store(Request $r)
    {
        return response()->json(Product::create($r->validate($this->rules())), 201);
    }

    #[OA\Put(path: '/api/products/{id}', summary: 'Remplacer un produit', security: [['apiKey' => []]], parameters: [new OA\Parameter(name: 'id', in: 'path', required: true, schema: new OA\Schema(type: 'integer'))], requestBody: new OA\RequestBody(required: true, content: new OA\JsonContent(ref: '#/components/schemas/ProductInput')), responses: [new OA\Response(response: 200, description: 'Produit modifié'), new OA\Response(response: 422, description: 'Validation échouée'), new OA\Response(response: 404, description: 'Introuvable')])]
    public function update(Request $r, Product $product)
    {
        $product->update($r->validate($this->rules()));

        return response()->json($product);
    }

    #[OA\Patch(path: '/api/products/{id}/price', summary: 'Modifier uniquement le prix', security: [['apiKey' => []]], parameters: [new OA\Parameter(name: 'id', in: 'path', required: true, schema: new OA\Schema(type: 'integer'))], requestBody: new OA\RequestBody(required: true, content: new OA\JsonContent(required: ['price'], properties: [new OA\Property(property: 'price', type: 'number', minimum: 0)])), responses: [new OA\Response(response: 200, description: 'Prix modifié'), new OA\Response(response: 422, description: 'Prix invalide'), new OA\Response(response: 404, description: 'Introuvable')])]
    public function price(Request $r, Product $product)
    {
        $product->update($r->validate(['price' => $this->rules()['price']]));

        return response()->json($product);
    }

    #[OA\Delete(path: '/api/products/{id}', summary: 'Supprimer un produit', security: [['apiKey' => []]], parameters: [new OA\Parameter(name: 'id', in: 'path', required: true, schema: new OA\Schema(type: 'integer'))], responses: [new OA\Response(response: 204, description: 'Suppression sans corps'), new OA\Response(response: 404, description: 'Introuvable')])]
    public function destroy(Product $product)
    {
        $product->delete();

        return response()->noContent();
    }

    private function rules()
    {
        return ['name' => 'required|string|max:255', 'price' => 'required|numeric|min:0|max:99999999.99|decimal:0,2'];
    }
}
