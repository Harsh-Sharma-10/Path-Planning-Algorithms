package com.example.Ecommerce_proj.Controller;

import com.example.Ecommerce_proj.Product.Product;
import com.example.Ecommerce_proj.Services.Services;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;

@RestController
@CrossOrigin
@RequestMapping("/api")
public class ApiController {
    @Autowired
    private Services sv;

    @GetMapping("products")
    public ResponseEntity<List<Product>>get_allproducts(){
        return new ResponseEntity<>(sv.get_allproducts(), HttpStatus.OK);
    }
    @GetMapping("product/{id}")
    public ResponseEntity<Product> get_byid(@PathVariable int id){
        Product product = sv.get_byid(id);
        if(product != null) {
            return new ResponseEntity<>(product, HttpStatus.OK);
        }else {
            return new ResponseEntity<>(HttpStatus.NOT_FOUND);
        }
    }
    @PostMapping("/product")
    public ResponseEntity<?>addproduct(@RequestPart Product product, @RequestPart MultipartFile image){
        try {
            Product product1 = sv.addproduct(product,image);
            return new ResponseEntity<>(product1,HttpStatus.CREATED);
        }
        catch(Exception e){
            return new ResponseEntity<>(e.getMessage(),HttpStatus.INTERNAL_SERVER_ERROR);
        }

    }

}
