<?php

namespace Tests\Feature;

use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\TestCase;

class ProductApiTest extends TestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();
        config(['api.key' => 'testing-only-key']);
    }

    private function auth()
    {
        return $this->withHeaders(['Authorization' => 'Bearer testing-only-key']);
    }

    public function test_authentication_required(): void
    {
        $this->getJson('/api/products')->assertUnauthorized();
    }

    public function test_crud_and_price(): void
    {
        $id = $this->auth()->postJson('/api/products', ['name' => 'Livre', 'price' => 10.25])->assertCreated()->json('id');
        $this->auth()->getJson("/api/products/$id")->assertOk();
        $this->auth()->putJson("/api/products/$id", ['name' => 'Autre', 'price' => 20])->assertOk();
        $this->auth()->patchJson("/api/products/$id/price", ['price' => 12.5])->assertOk()->assertJsonPath('price', 12.5);
        $this->auth()->deleteJson("/api/products/$id")->assertNoContent();
        $this->auth()->getJson("/api/products/$id")->assertNotFound();
    }

    public function test_invalid_payload(): void
    {
        $this->auth()->postJson('/api/products', ['name' => '', 'price' => -1])->assertUnprocessable();
        $this->assertDatabaseCount('products', 0);
    }

    public function test_health_and_documentation_generation(): void
    {
        $this->getJson('/api/health')->assertOk();
        $this->artisan('l5-swagger:generate')->assertExitCode(0);
        $this->assertFileExists(storage_path('api-docs/api-docs.json'));
    }
}
