package com.example.product;
import jakarta.persistence.*;
import java.math.BigDecimal;
@Entity @Table(name="products") public class Product {
 @Id @GeneratedValue(strategy=GenerationType.IDENTITY) public Long id;
 @Column(nullable=false) public String name;
 @Column(nullable=false,precision=10,scale=2) public BigDecimal price;
 public Product() {} public Product(String name,BigDecimal price) {this.name=name;this.price=price;}
}
