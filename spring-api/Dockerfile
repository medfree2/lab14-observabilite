# Construction isolée ; aucun JDK dans l’image finale.
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY pom.xml .
RUN mvn -B dependency:go-offline
COPY src src
RUN mvn -B package -DskipTests
FROM eclipse-temurin:21-jre-alpine
RUN apk add --no-cache curl && addgroup -S app && adduser -S app -u 10001 -G app
WORKDIR /app
COPY --from=build --chown=app:app /build/target/product-api-1.0.0.jar app.jar
USER app
EXPOSE 8080
HEALTHCHECK --interval=10s --start-period=60s CMD curl -fsS http://localhost:8080/api/health || exit 1
ENTRYPOINT ["java","-XX:MaxRAMPercentage=65","-jar","app.jar"]
