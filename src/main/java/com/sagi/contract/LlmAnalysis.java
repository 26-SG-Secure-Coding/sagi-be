package com.sagi.contract;

import java.util.List;

/**
 * LLM 이 채우도록 강제되는 응답 구조. 실제 JSON 스키마(필드 설명 포함)는
 * GeminiClient.RESPONSE_SCHEMA 에 있고, 이 레코드는 그 결과를 담는 그릇이다.
 *
 * 여기에 score/riskLevel 이 없는 것이 의도다. 등급과 점수는 백엔드가 계산하므로
 * 계약서 본문에 인젝션 문구가 섞여도 LLM 이 판정을 뒤집을 경로가 없다.
 */
public record LlmAnalysis(
		String summary,
		List<LlmFinding> findings) {

	public record LlmFinding(
			String severity,
			String title,
			String suspiciousText,
			String evidence,
			String suggestion,
			String templateReference) {
	}
}
