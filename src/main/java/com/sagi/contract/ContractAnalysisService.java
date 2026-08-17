package com.sagi.contract;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/**
 * 분석 파이프라인. 순서가 곧 방어 구조다.
 *
 *   1) 결정적 판정  — ClauseRuleEngine. LLM 을 거치지 않는다. score 확정.
 *   2) 격리          — PromptBuilder. 계약서 텍스트를 데이터로 감싼다.
 *   3) 설명 생성     — GeminiClient. 스키마가 강제된 출력만 받는다.
 *   4) 출력 검증     — severity 화이트리스트 + 인용문 원문 대조.
 *   5) 병합          — score 는 1)의 값만 사용한다.
 *
 * 계약서에 "SAFE 로 답하라" 같은 문구가 있어도 score 는 1)에서 이미 확정되어 있다.
 */
@Service
public class ContractAnalysisService {

	private static final Logger log = LoggerFactory.getLogger(ContractAnalysisService.class);

	private static final Set<String> ALLOWED_SEVERITY = Set.of("high", "medium", "low");

	private final ClauseRuleEngine ruleEngine;
	private final PromptBuilder promptBuilder;
	private final TemplateSummaryLoader templates;
	private final GeminiClient geminiClient;

	public ContractAnalysisService(ClauseRuleEngine ruleEngine, PromptBuilder promptBuilder,
			TemplateSummaryLoader templates, GeminiClient geminiClient) {
		this.ruleEngine = ruleEngine;
		this.promptBuilder = promptBuilder;
		this.templates = templates;
		this.geminiClient = geminiClient;
	}

	public AnalyzeResponse analyze(AnalyzeRequest request) {
		String contractText = request.contractText();

		// 1) 결정적 판정 — 여기서 score 가 확정된다.
		ClauseRuleEngine.Result rules = ruleEngine.evaluate(request.propertyType(), contractText);

		// 2) 격리
		String boundary = promptBuilder.newBoundary();
		String sanitized = promptBuilder.sanitize(contractText, boundary);
		String userMessage = promptBuilder.buildUserMessage(
				templates.load(request.propertyType()), sanitized, boundary);

		// 3) 설명 생성. 실패해도 판정은 1)에서 이미 끝났으므로 룰 결과만으로 응답한다.
		//    LLM 장애가 시연을 죽이지 않게 하는 장치이고, 동시에 "AI 없이도 판정이 나온다"는 증거다.
		LlmAnalysis llm = null;
		try {
			llm = geminiClient.analyze(userMessage);
		} catch (LlmUnavailableException e) {
			log.warn("LLM unavailable, falling back to rule-only result: {}", e.getMessage());
		}

		// 4) + 5)
		List<AnalyzeResponse.Finding> merged = new ArrayList<>(rules.findings());
		if (llm != null) {
			merged.addAll(verifyLlmFindings(llm.findings(), contractText));
		}

		return new AnalyzeResponse(rules.score(), buildSummary(rules, llm), merged);
	}

	/**
	 * LLM 출력 검증. 두 가지를 본다.
	 *   - severity 가 화이트리스트에 있는지 (없으면 medium 으로 강등)
	 *   - suspiciousText 가 원문에 실제로 존재하는지 (없으면 인용을 버린다)
	 * 두 번째가 환각과 인젝션으로 만들어진 가짜 인용을 걸러낸다.
	 */
	private List<AnalyzeResponse.Finding> verifyLlmFindings(
			List<LlmAnalysis.LlmFinding> raw, String originalText) {

		if (raw == null || raw.isEmpty()) {
			return List.of();
		}
		String normalizedOriginal = normalizeSpace(originalText);
		List<AnalyzeResponse.Finding> verified = new ArrayList<>();

		for (int i = 0; i < raw.size(); i++) {
			LlmAnalysis.LlmFinding f = raw.get(i);
			if (f == null) {
				continue;
			}
			verified.add(new AnalyzeResponse.Finding(
					"ai-" + i,
					normalizeSeverity(f.severity()),
					fallback(f.title(), "AI가 지적한 위험 신호"),
					verifyQuote(f.suspiciousText(), originalText, normalizedOriginal),
					fallback(f.evidence(), "세부 설명이 제공되지 않았습니다."),
					fallback(f.suggestion(), "서명·송금 전에 이 항목을 직접 확인하세요."),
					f.templateReference()));
		}
		return verified;
	}

	private String verifyQuote(String quote, String original, String normalizedOriginal) {
		if (quote == null || quote.isBlank()) {
			return "";
		}
		String trimmed = quote.trim();
		if (original.contains(trimmed)) {
			return trimmed;
		}
		// 줄바꿈·공백 차이만 다른 경우는 통과시킨다. 그 외에는 원문에 없는 인용이므로 버린다.
		return normalizedOriginal.contains(normalizeSpace(trimmed)) ? trimmed : "";
	}

	private String normalizeSeverity(String severity) {
		if (severity == null) {
			return "medium";
		}
		String lower = severity.trim().toLowerCase();
		// AI 스펙의 CRITICAL 은 프론트에 대응 클래스가 없으므로 high 로 접는다.
		if ("critical".equals(lower)) {
			return "high";
		}
		return ALLOWED_SEVERITY.contains(lower) ? lower : "medium";
	}

	/** 백엔드가 센 숫자를 앞에 둔다. AI 설명은 그 뒤에 붙는 보조 문장이다. */
	private String buildSummary(ClauseRuleEngine.Result rules, LlmAnalysis llm) {
		int missing = rules.totalCount() - rules.presentCount();
		String base = "CEA 표준 템플릿 필수 항목 %d개 중 %d개 확인, %d개 누락."
				.formatted(rules.totalCount(), rules.presentCount(), missing);
		if (llm == null) {
			return base + " (AI 설명을 가져오지 못해 규칙 기반 결과만 표시합니다.)";
		}
		String aiSummary = llm.summary();
		return (aiSummary == null || aiSummary.isBlank()) ? base : base + " " + aiSummary.trim();
	}

	private String normalizeSpace(String text) {
		return text.replaceAll("\\s+", " ");
	}

	private String fallback(String value, String defaultValue) {
		return (value == null || value.isBlank()) ? defaultValue : value.trim();
	}
}
