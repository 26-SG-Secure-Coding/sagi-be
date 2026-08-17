package com.sagi;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class SagiApplication {

	public static void main(String[] args) {
		SpringApplication.run(SagiApplication.class, args);
	}

}
