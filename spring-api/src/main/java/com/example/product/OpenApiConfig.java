package com.example.product;
import org.springframework.context.annotation.*;
import io.swagger.v3.oas.models.*;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityScheme;
@Configuration public class OpenApiConfig { @Bean OpenAPI openapi(){return new OpenAPI().info(new Info().title("API Produits — Spring Boot").version("1.0.0")).components(new Components().addSecuritySchemes("apiKey",new SecurityScheme().type(SecurityScheme.Type.HTTP).scheme("bearer")));} }
