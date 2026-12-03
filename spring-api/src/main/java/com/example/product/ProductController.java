package com.example.product;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import java.math.BigDecimal;
import java.util.List;
import org.springframework.data.domain.Sort;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import io.swagger.v3.oas.annotations.*;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
@RestController @RequestMapping("/api/products") @SecurityRequirement(name="apiKey")
public class ProductController {
 private final ProductRepository repo;
 public ProductController(ProductRepository repo) {this.repo=repo;}
 private Product find(Long id) {return repo.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Produit introuvable"));}
 @GetMapping @Operation(summary="Lister les produits") public List<Product> all(){return repo.findAll(Sort.by("id"));}
 @GetMapping("/{id}") @Operation(summary="Consulter un produit") @ApiResponse(responseCode="404",description="Produit introuvable") public Product one(@PathVariable Long id){return find(id);}
 @PostMapping @Operation(summary="Créer un produit") @ApiResponse(responseCode="201",description="Produit créé") public ResponseEntity<Product> create(@Valid @RequestBody ProductInput dto){return ResponseEntity.status(201).body(repo.save(new Product(dto.name(),dto.price())));}
 @PutMapping("/{id}") @Operation(summary="Remplacer un produit") public Product update(@PathVariable Long id,@Valid @RequestBody ProductInput dto){Product p=find(id);p.name=dto.name();p.price=dto.price();return repo.save(p);}
 public record PriceInput(@NotNull @DecimalMin("0.00") @Digits(integer=8,fraction=2) BigDecimal price){}
 @PatchMapping("/{id}/price") @Operation(summary="Modifier uniquement le prix") public Product price(@PathVariable Long id,@Valid @RequestBody PriceInput dto){Product p=find(id);p.price=dto.price();return repo.save(p);}
 @DeleteMapping("/{id}") @Operation(summary="Supprimer un produit") @ApiResponse(responseCode="204",description="Suppression réussie") public ResponseEntity<Void> delete(@PathVariable Long id){repo.delete(find(id));return ResponseEntity.noContent().build();}
}
