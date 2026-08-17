package com.sagi.contract;

import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 결정적(deterministic) 판정 계층. LLM 을 거치지 않는다.
 *
 * 두 가지를 한다.
 *   1) CEA 템플릿의 필수 항목이 계약서에 있는지 센다 → score(충족률)
 *   2) 알려진 위험 문구를 정규식으로 잡는다 → 교차검증용 findings
 *
 * score 는 "AI 가 매긴 위험도"가 아니라 "CEA 템플릿 항목 대비 충족 개수"다.
 * 심사에서 근거를 물으면 CEA 템플릿 v1.4 항목 목록을 그대로 제시할 수 있다.
 */
@Component
public class ClauseRuleEngine {

	/** 필수 항목 1개. keywords 중 하나라도 있으면 '확인됨'으로 센다. */
	private record RequiredClause(String id, String label, String templateRef, List<String> keywords) {
	}

	private record RiskRule(String id, String severity, String title, Pattern pattern,
			String evidence, String suggestion, String templateRef) {
	}

	public record Result(
			int score,
			int presentCount,
			int totalCount,
			List<String> missingLabels,
			List<AnalyzeResponse.Finding> findings) {
	}

	/** HDB / PRIVATE 공통. 출처: docs/reference/CEA_*_TEMPLATE_SUMMARY.md → Core Schedule Items */
	private static final List<RequiredClause> COMMON = List.of(
			new RequiredClause("LANDLORD_IDENTITY", "집주인 신원(이름·신분번호·연락처)",
					"Particulars of landlord", List.of("landlord", "lessor")),
			new RequiredClause("TENANT_IDENTITY", "세입자 신원",
					"Particulars of tenant", List.of("tenant", "lessee")),
			new RequiredClause("PROPERTY_ADDRESS", "주소",
					"Address of the premises", List.of("address", "premises at", "block ")),
			new RequiredClause("TENANCY_PERIOD", "임대 기간",
					"Tenancy period", List.of("tenancy period", "term of", "commencement date")),
			new RequiredClause("MONTHLY_RENT", "월 임대료",
					"Monthly rent amount", List.of("monthly rent", "rent of", "rental of")),
			new RequiredClause("PAYMENT_RECIPIENT", "수취 계좌 정보",
					"Payment recipient details", List.of("account name", "account number", "bank code", "paynow")),
			new RequiredClause("SECURITY_DEPOSIT", "보증금 금액",
					"Security deposit amount", List.of("security deposit", "deposit of", "earnest")),
			new RequiredClause("DEPOSIT_REFUND", "보증금 환급·공제 조건",
					"Security deposit refund and deduction", List.of("refund", "deduct")),
			new RequiredClause("MINOR_REPAIR_CAP", "소액 수리 상한",
					"Minor repair cap", List.of("minor repair", "repair cap", "per incident")),
			new RequiredClause("DIPLOMATIC_CLAUSE", "외국인 조기 해지 조항(Diplomatic clause)",
					"Diplomatic or break clause", List.of("diplomatic clause", "break clause", "early termination")),
			new RequiredClause("INVENTORY", "가구·비품 목록",
					"Inventory list", List.of("inventory", "fixtures and fittings")),
			new RequiredClause("STAMP_DUTY", "인지세 부담 주체",
					"Stamp fee responsibility", List.of("stamp duty", "stamp fee")),
			new RequiredClause("SIGNATURES", "서명",
					"Landlord and tenant signature", List.of("signature", "signed by", "witness")));

	/** HDB 전용. 출처: CEA_HDB_TEMPLATE_SUMMARY.md → HDB-Specific High-Risk Signals */
	private static final RequiredClause HDB_APPROVAL = new RequiredClause(
			"HDB_APPROVAL", "HDB 임대 승인 언급",
			"Landlord has HDB approval to rent out the flat",
			List.of("hdb approval", "approval from hdb", "hdb's approval", "hdb consent"));

	/** sagi-fe App.tsx 의 정규식 룰을 백엔드로 옮긴 것. AI 결과와 교차검증한다. */
	private static final List<RiskRule> RISK_RULES = List.of(
			new RiskRule("viewing-fee", "high", "집을 보기 전에 돈을 요구함",
					Pattern.compile("viewing fee|pay[^.]{0,40}view|fee[^.]{0,40}viewing", Pattern.CASE_INSENSITIVE),
					"집을 직접 보기 전에 비용을 요구하는 조항입니다. 싱가포르 경찰과 CEA가 공통으로 지적하는 대표적 위험 신호입니다.",
					"집을 보기 전에는 어떤 예약금도 보내지 마세요.",
					"CEA rental scam guidance"),
			new RiskRule("agent-money", "high", "집주인이 아닌 사람 계좌로 송금",
					Pattern.compile("agent[^.]{0,40}personal|personal (bank|account)|third party|transfer[^.]{0,30}agent",
							Pattern.CASE_INSENSITIVE),
					"보증금이 집주인이 아닌 중개인·대리인 계좌로 흘러가는 구조입니다.",
					"수취 계좌 명의가 집주인 본인인지 확인하고, 개인 계좌 송금은 거절하세요.",
					"Payment recipient details"),
			new RiskRule("non-refundable", "medium", "보증금을 조건 없이 반환 불가로 규정",
					Pattern.compile("non[- ]?refundable|no refund|forfeit", Pattern.CASE_INSENSITIVE),
					"환급 조건을 명시하지 않고 반환 불가로 못박은 조항입니다.",
					"어떤 경우에 얼마가 공제되는지 서면으로 받아두세요.",
					"Security deposit clause"),
			new RiskRule("missing-contact", "medium", "집주인 정보를 서명 후에 알려준다고 함",
					Pattern.compile("landlord contact[^.]{0,40}after|provided after signing|not disclose",
							Pattern.CASE_INSENSITIVE),
					"서명 전에 집주인 신원을 확인할 수 없는 구조입니다.",
					"서명·송금 전에 집주인 전체 이름과 연락처를 요구하세요.",
					"Particulars of landlord and tenant"),
			new RiskRule("all-repairs", "low", "모든 수리 비용을 세입자 부담으로 규정",
					Pattern.compile("all repairs|all maintenance|borne by the tenant", Pattern.CASE_INSENSITIVE),
					"상한 없이 모든 수리 비용을 세입자에게 넘기는 조항입니다.",
					"소액 수리 상한과 집주인·세입자 책임 분담을 명확히 요구하세요.",
					"Minor repair and maintenance terms"));

	public Result evaluate(String propertyType, String contractText) {
		String lower = contractText.toLowerCase();

		List<RequiredClause> required = new ArrayList<>(COMMON);
		if ("hdb".equals(propertyType)) {
			required.add(HDB_APPROVAL);
		}

		List<String> missing = new ArrayList<>();
		int present = 0;
		for (RequiredClause clause : required) {
			if (clause.keywords().stream().anyMatch(lower::contains)) {
				present++;
			} else {
				missing.add(clause.label());
			}
		}

		List<AnalyzeResponse.Finding> findings = new ArrayList<>();

		// 누락된 필수 항목을 finding 으로 노출한다. 근거가 CEA 템플릿 항목이므로 방어 가능하다.
		for (RequiredClause clause : required) {
			if (clause.keywords().stream().noneMatch(lower::contains)) {
				findings.add(new AnalyzeResponse.Finding(
						"missing-" + clause.id().toLowerCase().replace('_', '-'),
						severityForMissing(clause.id()),
						"필수 항목 누락: " + clause.label(),
						"",
						"CEA 표준 임대차계약서 템플릿에 있는 항목인데 이 계약서에서는 찾지 못했습니다.",
						clause.label() + " 항목을 계약서에 추가해달라고 요구하세요.",
						clause.templateRef()));
			}
		}

		// 위험 문구 정규식. AI 가 놓치거나 인젝션에 속아도 이건 그대로 발동한다.
		for (RiskRule rule : RISK_RULES) {
			Matcher matcher = rule.pattern().matcher(contractText);
			if (matcher.find()) {
				findings.add(new AnalyzeResponse.Finding(
						rule.id(),
						rule.severity(),
						rule.title(),
						lineAround(contractText, matcher.start()),
						rule.evidence(),
						rule.suggestion(),
						rule.templateRef()));
			}
		}

		int score = Math.round(present * 100f / required.size());
		return new Result(score, present, required.size(), missing, findings);
	}

	/** 결제·신원 관련 누락은 high, 나머지는 medium. 근거: CEA 요약의 High-Risk Signals 분류. */
	private String severityForMissing(String clauseId) {
		return switch (clauseId) {
			case "LANDLORD_IDENTITY", "PAYMENT_RECIPIENT", "DEPOSIT_REFUND", "HDB_APPROVAL", "SIGNATURES" -> "high";
			case "PROPERTY_ADDRESS", "TENANCY_PERIOD", "MONTHLY_RENT", "SECURITY_DEPOSIT", "DIPLOMATIC_CLAUSE" -> "medium";
			default -> "low";
		};
	}

	/** 매칭 지점이 포함된 한 줄만 잘라 근거로 보여준다. 사용자가 부정문 여부를 눈으로 확인할 수 있다. */
	private String lineAround(String text, int index) {
		int start = text.lastIndexOf('\n', index) + 1;
		int end = text.indexOf('\n', index);
		if (end < 0) {
			end = text.length();
		}
		String line = text.substring(start, end).trim();
		return line.length() > 300 ? line.substring(0, 300) + "..." : line;
	}
}
