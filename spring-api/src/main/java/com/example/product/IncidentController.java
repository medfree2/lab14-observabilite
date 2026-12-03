package com.example.product;
import java.util.Map;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;
@RestController @ConditionalOnProperty(name="lab.incidents.enabled",havingValue="true")
public class IncidentController {
 @GetMapping("/api/lab/error") public Map<String,String> fail(){throw new NullPointerException("Incident volontaire du laboratoire");}
}
