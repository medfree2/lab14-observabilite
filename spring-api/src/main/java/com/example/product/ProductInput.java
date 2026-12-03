package com.example.product;
import jakarta.validation.constraints.*;
import java.math.BigDecimal;
public record ProductInput(@NotBlank @Size(max=255) String name, @NotNull @DecimalMin("0.00") @Digits(integer=8,fraction=2) BigDecimal price) {}
