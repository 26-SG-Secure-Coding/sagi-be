# ---- build ----
# gradlew 대신 공식 Gradle 이미지를 쓴다. Windows 체크아웃의 CRLF 로 래퍼 스크립트가
# 리눅스 컨테이너에서 깨지는 사고를 피하기 위함이다. 버전은 gradle-wrapper.properties 와 맞춘다.
FROM gradle:8.14.4-jdk21 AS build
WORKDIR /app
COPY build.gradle settings.gradle ./
# 의존성 레이어를 소스와 분리해 재빌드를 빠르게 한다. 실패해도 다음 단계에서 다시 받는다.
RUN gradle --no-daemon dependencies > /dev/null 2>&1 || true
COPY src src
RUN gradle --no-daemon bootJar

# ---- run ----
FROM eclipse-temurin:21-jre
WORKDIR /app
COPY --from=build /app/build/libs/*.jar app.jar
# 시크릿은 실행 시점에 환경변수로만 주입한다 (GEMINI_API_KEY 또는 GOOGLE_API_KEY).
ENV PORT=8080
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
