package com.example.product;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
@Component public class ApiKeyFilter extends OncePerRequestFilter {
 private final byte[] expected;
 public ApiKeyFilter(@Value("${api.key}") String key){if(key.isBlank())throw new IllegalArgumentException("API_KEY doit être configurée");expected=("Bearer "+key).getBytes(StandardCharsets.UTF_8);}
 @Override protected void doFilterInternal(HttpServletRequest req,HttpServletResponse res,FilterChain chain)throws ServletException,IOException{
  if((req.getRequestURI().startsWith("/api/products") || req.getRequestURI().startsWith("/api/lab"))) {String header=req.getHeader("Authorization");if(header==null||!MessageDigest.isEqual(expected,header.getBytes(StandardCharsets.UTF_8))){res.setStatus(401);res.setContentType("application/json");res.getWriter().write("{\"message\":\"Authentification requise\"}");return;}}
  chain.doFilter(req,res);
 }
}
