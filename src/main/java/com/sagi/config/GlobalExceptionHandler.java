package com.sagi.config;

import com.sagi.contract.LlmUnavailableException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.Map;

/**
 * 에러 응답에 스택트레이스나 내부 경로를 절대 담지 않는다. 상세는 서버 로그에만 남는다.
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

	private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

	@ExceptionHandler(MethodArgumentNotValidException.class)
	public ResponseEntity<Map<String, String>> onValidation(MethodArgumentNotValidException e) {
		String field = e.getBindingResult().getFieldErrors().stream()
				.findFirst()
				.map(err -> err.getField())
				.orElse("request");
		return ResponseEntity.badRequest().body(Map.of(
				"error", "invalid_request",
				"field", field));
	}

	@ExceptionHandler(LlmUnavailableException.class)
	public ResponseEntity<Map<String, String>> onLlmUnavailable(LlmUnavailableException e) {
		log.warn("LLM unavailable: {}", e.getMessage());
		return ResponseEntity.status(HttpStatus.BAD_GATEWAY).body(Map.of(
				"error", "analysis_unavailable",
				"message", "분석 서비스에 일시적으로 연결할 수 없습니다."));
	}

	@ExceptionHandler(Exception.class)
	public ResponseEntity<Map<String, String>> onUnexpected(Exception e) {
		log.error("Unhandled exception", e);
		return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(Map.of(
				"error", "internal_error"));
	}
}
