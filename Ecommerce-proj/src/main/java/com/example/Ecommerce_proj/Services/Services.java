package com.example.Ecommerce_proj.Services;

import com.example.Ecommerce_proj.Product.Product;
import com.example.Ecommerce_proj.Repo.Repository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import java.lang.String;
import java.io.IOException;
import java.util.List;

@Service
@Component
public class Services {
    @Autowired
    Repository rsp;
    public List<Product> get_allproducts(){
        return rsp.findAll();
    }
    public Product get_byid(int id){
        return rsp.findById(id).orElse(null);
    }

    public void delete(int id){
        rsp.deleteById(id);
    }

    public Product addproduct(Product product, MultipartFile image) throws IOException {
        product.setImageName(image.getOriginalFilename());
        product.setImageType(image.getContentType());
        product.setImageDate(image.getBytes());
        return rsp.save(product);
    }
}

