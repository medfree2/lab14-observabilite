package com.example.product;
import org.springframework.web.bind.annotation.*;
import org.springframework.jdbc.core.JdbcTemplate;
import java.util.Map;
@RestController public class HealthController { private final JdbcTemplate db; public HealthController(JdbcTemplate db){this.db=db;} @GetMapping("/api/health") public Map<String,String> health(){db.queryForObject("SELECT 1",Integer.class);return Map.of("status","ok");} }
