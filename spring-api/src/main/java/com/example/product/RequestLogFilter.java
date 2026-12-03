package com.example.product;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.IOException;
import org.slf4j.*;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
@Component public class RequestLogFilter extends OncePerRequestFilter {
 private static final Logger log=LoggerFactory.getLogger(RequestLogFilter.class);
 @Override protected void doFilterInternal(HttpServletRequest req,HttpServletResponse res,FilterChain chain)throws ServletException,IOException {
  long start=System.nanoTime(); boolean failed=false;
  try {chain.doFilter(req,res);} catch(ServletException|IOException|RuntimeException e){failed=true;throw e;}
  finally {String route=req.getRequestURI().replaceAll("/[0-9]+(?=/|$)","/{id}");
   log.atInfo().addKeyValue("application","spring").addKeyValue("method",req.getMethod()).addKeyValue("route",route).addKeyValue("status",failed?500:res.getStatus()).addKeyValue("duration_ms",(System.nanoTime()-start)/1e6).log("requete_http");}
 }
}
