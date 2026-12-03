<?php

namespace Database\Seeders;

use App\Models\Product;
use Illuminate\Database\Seeder;

class DatabaseSeeder extends Seeder
{
    public function run(): void
    {
        foreach ([['Produit A', 10.99], ['Produit B', 15.49], ['Produit C', 7.25]] as [$name,$price]) {
            Product::firstOrCreate(['name' => $name], ['price' => $price]);
        }
    }
}
