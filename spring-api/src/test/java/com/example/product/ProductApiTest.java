package com.example.product;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import com.fasterxml.jackson.databind.ObjectMapper;
@SpringBootTest @AutoConfigureMockMvc class ProductApiTest {
 @Autowired MockMvc mvc; @Autowired ProductRepository repo; @Autowired ObjectMapper json;
 @BeforeEach void clean(){repo.deleteAll();}
 @Test void authenticationRequired()throws Exception{mvc.perform(get("/api/products")).andExpect(status().isUnauthorized());}
 @Test void crudAndPrice()throws Exception{
  String raw=mvc.perform(post("/api/products").header("Authorization","Bearer testing-only-key").contentType("application/json").content("{\"name\":\"Livre\",\"price\":10.25}")).andExpect(status().isCreated()).andReturn().getResponse().getContentAsString();long id=json.readTree(raw).get("id").asLong();
  mvc.perform(get("/api/products/"+id).header("Authorization","Bearer testing-only-key")).andExpect(status().isOk()).andExpect(jsonPath("$.name").value("Livre"));
  mvc.perform(patch("/api/products/"+id+"/price").header("Authorization","Bearer testing-only-key").contentType("application/json").content("{\"price\":12.5}")).andExpect(status().isOk()).andExpect(jsonPath("$.price").value(12.5));
  mvc.perform(put("/api/products/"+id).header("Authorization","Bearer testing-only-key").contentType("application/json").content("{\"name\":\"Autre\",\"price\":20}")).andExpect(status().isOk());
  mvc.perform(delete("/api/products/"+id).header("Authorization","Bearer testing-only-key")).andExpect(status().isNoContent());
  mvc.perform(get("/api/products/"+id).header("Authorization","Bearer testing-only-key")).andExpect(status().isNotFound());
 }
 @Test void rejectsInvalidPayload()throws Exception{mvc.perform(post("/api/products").header("Authorization","Bearer testing-only-key").contentType("application/json").content("{\"name\":\"\",\"price\":-1}")).andExpect(status().isBadRequest());Assertions.assertEquals(0,repo.count());}
 @Test void openapiAndHealth()throws Exception{mvc.perform(get("/v3/api-docs")).andExpect(status().isOk()).andExpect(jsonPath("$.paths['/api/products/{id}/price']").exists());mvc.perform(get("/api/health")).andExpect(status().isOk());}
}
