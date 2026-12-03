# Construction isolée ; aucun JDK dans l’image finale.
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY pom.xml .
RUN --mount=type=cache,target=/root/.m2 for attempt in 1 2 3; do if mvn -U -B dependency:go-offline; then exit 0; fi; sleep $((attempt * 20)); done; exit 1
COPY src src
RUN --mount=type=cache,target=/root/.m2 for attempt in 1 2 3; do if mvn -U -B package -DskipTests; then exit 0; fi; sleep $((attempt * 20)); done; exit 1
FROM eclipse-temurin:21-jre-alpine
RUN apk add --no-cache curl && addgroup -S app && adduser -S app -u 10001 -G app
WORKDIR /app
COPY --from=build --chown=app:app /build/target/product-api-1.0.0.jar app.jar
USER app
EXPOSE 8080
HEALTHCHECK --interval=10s --start-period=60s CMD curl -fsS http://localhost:8080/api/health || exit 1
ENTRYPOINT ["java","-XX:MaxRAMPercentage=65","-jar","app.jar"]
