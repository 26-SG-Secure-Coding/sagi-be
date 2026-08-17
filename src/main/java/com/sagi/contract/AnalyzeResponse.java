package com.sagi.contract;

import java.util.List;

/**
 * 프론트 normalizeAnalysis() 가 읽는 필드 이름과 정확히 일치시킨다.
 * - score      : CEA 템플릿 필수 항목 충족률(0~100). 높을수록 안전.
 * - findings[] : severity 는 소문자 3종('high'|'medium'|'low') — 프론트 isSeverity() 기준.
 */
public record AnalyzeResponse(
		int score,
		String summary,
		List<Finding> findings) {

	public record Finding(
			String id,
			String severity,
			String title,
			String suspiciousText,
			String evidence,
			String suggestion,
			String templateReference) {
	}
}
