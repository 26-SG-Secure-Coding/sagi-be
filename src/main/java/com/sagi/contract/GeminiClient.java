package com.sagi.contract;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.google.genai.Client;
import com.google.genai.types.Content;
import com.google.genai.types.GenerateContentConfig;
import com.google.genai.types.GenerateContentResponse;
import com.google.genai.types.HttpOptions;
import com.google.genai.types.Part;
import com.sagi.config.GeminiProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import java.util.List;
import java.util.Map;

/**
 * Gemini generateContent 호출. 이 계층은 "설명 생성" 전용이다.
 * 점수·등급은 ClauseRuleEngine 이 계산하므로 여기서 무엇이 돌아오든 판정은 바뀌지 않는다.
 *
 * 응답은 responseSchema(LlmAnalysis 구조)로 강제한다. 스키마 밖 출력은 API 단계에서 거부된다.
 */
@Component
public class GeminiClient {

	private static final Logger log = LoggerFactory.getLogger(GeminiClient.class);

	/**
	 * LlmAnalysis 레코드와 1:1 대응하는 JSON 스키마.
	 * score/riskLevel 필드가 없는 것이 의도다 — 판정은 룰 엔진의 몫이다.
	 */
	private static final Map<String, Object> RESPONSE_SCHEMA = Map.of(
			"type", "object",
			"properties", Map.of(
					"summary", Map.of(
							"type", "string",
							"description", "One or two sentences for the tenant, in Korean. "
									+ "Do not claim the contract is legally valid or invalid."),
					"findings", Map.of(
							"type", "array",
							"description", "Risk signals found in the contract text. Empty list if none.",
							"items", Map.of(
									"type", "object",
									"properties", Map.of(
											"severity", Map.of(
													"type", "string",
													"enum", List.of("high", "medium", "low")),
											"title", Map.of(
													"type", "string",
													"description", "Short title of the risk, in Korean."),
											"suspiciousText", Map.of(
													"type", "string",
													"description", "The exact sentence quoted verbatim from the contract text. "
															+ "Empty string if the risk is a missing clause with no sentence to quote."),
											"evidence", Map.of(
													"type", "string",
													"description", "Why this is risky for the tenant, in Korean."),
											"suggestion", Map.of(
													"type", "string",
													"description", "What the tenant should verify or ask before paying, in Korean."),
											"templateReference", Map.of(
													"type", "string",
													"description", "Which CEA template item this relates to, in English.")),
									"required", List.of("severity", "title", "suspiciousText",
											"evidence", "suggestion", "templateReference")))),
			"required", List.of("summary", "findings"));

	private final GeminiProperties props;
	// Boot 4 webmvc 스타터는 ObjectMapper 를 빈으로 노출하지 않으므로 여기서 직접 만든다.
	private final ObjectMapper objectMapper = new ObjectMapper()
			.configure(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES, false);
	private volatile Client delegate;

	public GeminiClient(GeminiProperties props) {
		this.props = props;
	}

	public LlmAnalysis analyze(String userMessage) {
		GenerateContentConfig config = GenerateContentConfig.builder()
				.systemInstruction(Content.fromParts(Part.fromText(PromptBuilder.SYSTEM_PROMPT)))
				.responseMimeType("application/json")
				.responseJsonSchema(RESPONSE_SCHEMA)
				.candidateCount(1)
				.maxOutputTokens(props.maxOutputTokens())
				.build();

		try {
			GenerateContentResponse response = client().models
					.generateContent(props.model(), userMessage, config);
			String json = response.text();
			if (json == null || json.isBlank()) {
				throw new LlmUnavailableException("LLM returned no content");
			}
			return objectMapper.readValue(json, LlmAnalysis.class);
		} catch (LlmUnavailableException e) {
			throw e;
		} catch (JsonProcessingException e) {
			// 스키마 강제를 통과했는데 파싱이 깨지는 경우. 원문은 로그에만 남긴다.
			log.error("Gemini returned unparseable JSON", e);
			throw new LlmUnavailableException("LLM returned malformed JSON", e);
		} catch (RuntimeException e) {
			// 내부 메시지는 로그에만. 클라이언트에는 일반화된 502 만 내려간다.
			log.error("Gemini API call failed", e);
			throw new LlmUnavailableException("LLM call failed", e);
		}
	}

	private Client client() {
		if (!props.configured()) {
			throw new LlmUnavailableException("GEMINI_API_KEY is not configured");
		}
		Client local = delegate;
		if (local == null) {
			synchronized (this) {
				local = delegate;
				if (local == null) {
					local = Client.builder()
							.apiKey(props.apiKey())
							.httpOptions(HttpOptions.builder()
									.timeout((int) (props.timeoutSeconds() * 1000))
									.build())
							.build();
					delegate = local;
				}
			}
		}
		return local;
	}
}
