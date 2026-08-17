package com.sagi.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Gemini API 설정. api-key 는 환경변수 GEMINI_API_KEY(또는 GOOGLE_API_KEY)로만 주입된다.
 */
@ConfigurationProperties(prefix = "sagi.gemini")
public record GeminiProperties(
		String apiKey,
		String model,
		int maxOutputTokens,
		long timeoutSeconds) {

	public boolean configured() {
		return apiKey != null && !apiKey.isBlank();
	}
}
