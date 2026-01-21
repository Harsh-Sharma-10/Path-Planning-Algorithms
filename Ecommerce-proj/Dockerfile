# Use Java 21 runtime (Eclipse Temurin is stable and up-to-date)
FROM eclipse-temurin:21-jdk

LABEL authors="Harsh"

# Create an app directory
WORKDIR /app

# Copy your jar into the container
COPY target/ecom-demo.jar /app/ecom-demo.jar

# Expose the port (Spring Boot default)
EXPOSE 8080

# Run the application
ENTRYPOINT ["java", "-jar", "/app/ecom-demo.jar"]
