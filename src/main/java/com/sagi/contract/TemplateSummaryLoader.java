package com.sagi.contract;

import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * CEA 템플릿 요약을 classpath 에서 1회 읽어 캐시한다.
 * 원본은 docs/reference/ 에 있고, 빌드에 포함되도록 src/main/resources/reference/ 로 복사해 둔다.
 */
@Component
public class TemplateSummaryLoader {

	private static final Map<String, String> PATHS = Map.of(
			"hdb", "reference/CEA_HDB_TEMPLATE_SUMMARY.md",
			"private", "reference/CEA_PRIVATE_TEMPLATE_SUMMARY.md");

	private final Map<String, String> cache = new ConcurrentHashMap<>();

	public String load(String propertyType) {
		return cache.computeIfAbsent(propertyType, this::read);
	}

	private String read(String propertyType) {
		String path = PATHS.get(propertyType);
		if (path == null) {
			throw new IllegalArgumentException("unsupported propertyType");
		}
		try (InputStream in = new ClassPathResource(path).getInputStream()) {
			return new String(in.readAllBytes(), StandardCharsets.UTF_8);
		} catch (IOException e) {
			throw new IllegalStateException("CEA template summary not found on classpath: " + path, e);
		}
	}
}
