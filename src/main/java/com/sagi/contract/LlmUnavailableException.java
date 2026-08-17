package com.sagi.contract;

/** LLM 호출이 불가능하거나 실패했을 때. 502 로 매핑되고, 프론트는 데모 폴백으로 전환한다. */
public class LlmUnavailableException extends RuntimeException {

	public LlmUnavailableException(String message) {
		super(message);
	}

	public LlmUnavailableException(String message, Throwable cause) {
		super(message, cause);
	}
}
