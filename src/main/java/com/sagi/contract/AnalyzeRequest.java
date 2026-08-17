package com.sagi.contract;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/**
 * 프론트(sagi-fe App.tsx)가 보내는 요청 형태와 1:1 로 맞춘다.
 * propertyType 은 소문자 'hdb' | 'private'.
 */
public record AnalyzeRequest(
		@NotBlank
		@Pattern(regexp = "hdb|private", message = "propertyType must be 'hdb' or 'private'")
		String propertyType,

		@NotBlank
		@Size(max = 200_000, message = "contractText is too large")
		String contractText) {
}
