<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Product extends Model
{
    public $timestamps = false;

    protected $fillable = ['name', 'price'];

    protected $casts = ['id' => 'integer', 'price' => 'float'];

    protected $visible = ['id', 'name', 'price'];
}
