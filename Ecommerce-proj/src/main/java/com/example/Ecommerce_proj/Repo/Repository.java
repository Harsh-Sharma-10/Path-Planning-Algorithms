package com.example.Ecommerce_proj.Repo;

import com.example.Ecommerce_proj.Product.Product;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Component;

@org.springframework.stereotype.Repository
@Component
public interface Repository extends JpaRepository<Product,Integer> {

}