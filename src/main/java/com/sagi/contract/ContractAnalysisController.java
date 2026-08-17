package com.sagi.contract;

import jakarta.validation.Valid;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 경로는 프론트(sagi-fe App.tsx 의 API_PATH)에 맞춘 /api/analyze-contract 이다.
 * 개발 중에는 vite proxy(127.0.0.1:8080)가 이 경로로 넘긴다.
 */
@RestController
@RequestMapping("/api")
public class ContractAnalysisController {

	private final ContractAnalysisService service;

	public ContractAnalysisController(ContractAnalysisService service) {
		this.service = service;
	}

	@PostMapping(path = "/analyze-contract", consumes = MediaType.APPLICATION_JSON_VALUE,
			produces = MediaType.APPLICATION_JSON_VALUE)
	public AnalyzeResponse analyze(@Valid @RequestBody AnalyzeRequest request) {
		return service.analyze(request);
	}
}
