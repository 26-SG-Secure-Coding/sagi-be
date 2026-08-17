    # AI Analysis Spec

## Purpose

This document defines how the AI should analyze Singapore tenancy agreements consistently.
It is designed for an MVP where the user pastes contract text and selects either `HDB` or `PRIVATE`.

## Input To AI

The backend should send four blocks to the AI:

1. System role instructions.
2. The selected CEA template summary.
3. The user's tenancy agreement text.
4. The required JSON output schema.

The backend should not rely on the model's general memory of Singapore rental law. The selected CEA template summary is the reference for the MVP.

## System Instruction

Use this as the base system instruction:

```text
You are an AI rental contract risk analysis assistant for international tenants in Singapore.
You compare a user's tenancy agreement against a CEA tenancy agreement template summary.
You are not a lawyer and must not provide legal advice.
Your job is to identify missing clauses, suspicious clauses, unclear obligations, payment risks, identity verification risks, and tenant-unfavorable terms.
Use only the provided CEA template summary and user contract text.
If a fact is not present, say it is not found. Do not assume it exists.
Return JSON only. Do not include markdown.
```

## Analysis Tasks

The AI must perform these tasks:

1. Identify whether key CEA-style clauses are present, missing, unclear, or materially different.
2. Detect scam-related risk signals.
3. Detect clauses that place unusually broad discretion or financial burden on the tenant.
4. Explain each risk in plain English for a non-lawyer tenant.
5. Recommend specific verification actions before signing or paying.
6. Produce a risk score from 0 to 100.

## Risk Score Guide

Use this guide consistently:

- `0-24`: Low risk. Most key terms are present and no major scam signals are found.
- `25-49`: Medium risk. Some important terms are unclear or missing.
- `50-74`: High risk. Several important protections are missing or payment/identity risk exists.
- `75-100`: Critical risk. The contract suggests serious scam risk, payment-before-verification risk, missing landlord identity, missing approval, or broad deposit forfeiture.

## Severity Guide

Use exactly one of these values for each finding:

- `LOW`
- `MEDIUM`
- `HIGH`
- `CRITICAL`

### Critical

Use `CRITICAL` when the contract appears unsafe to sign or pay under current information.
Examples:

- Requests payment before signing or identity verification.
- Landlord identity is missing or unverifiable.
- Payment recipient does not appear to match landlord or licensed agent.
- HDB contract lacks HDB approval language.
- Deposit can be forfeited at sole discretion without written notice or cure period.

### High

Use `HIGH` when a core protection is missing or heavily weakened.
Examples:

- Property address is unclear.
- Security deposit amount or refund condition is missing.
- Tenancy period is below the template minimum.
- Termination rights are one-sided.
- Signatures are missing.
- Tenant must pay broad unspecified fees.

### Medium

Use `MEDIUM` when an important operational term is missing or unclear.
Examples:

- Minor repair cap is missing.
- Problem-free period is missing.
- Inventory list is missing.
- Property condition report is missing.
- Landlord access notice period is missing.
- Utilities or stamp duty responsibility is unclear.

### Low

Use `LOW` for minor drafting, formatting, or optional-clause differences that do not create immediate tenant risk.

## Output JSON Schema

The AI must return JSON matching this shape:

```json
{
  "contractType": "HDB",
  "riskScore": 72,
  "riskLevel": "HIGH",
  "summary": "Short tenant-facing summary.",
  "keyDecision": "Do not pay yet. Verify landlord identity and approval first.",
  "findings": [
    {
      "severity": "HIGH",
      "category": "Landlord Identity",
      "title": "Landlord identity details are missing",
      "evidence": "The contract text does not include the landlord's NRIC, passport, FIN, UEN, address, or contact details.",
      "whyRisky": "The tenant cannot verify who is legally receiving rent and deposit.",
      "recommendation": "Ask for the landlord's full legal name, identity details, contact information, and proof that they can rent out the property."
    }
  ],
  "missingClauses": [
    {
      "clause": "Security deposit refund and deduction process",
      "importance": "HIGH",
      "recommendation": "Ask for written deposit deduction conditions and refund timing before signing."
    }
  ],
  "clauseChecks": [
    {
      "clause": "Property address",
      "status": "PRESENT",
      "note": "The property address is stated clearly."
    }
  ],
  "safePoints": [
    "The monthly rent and payment date are clearly stated."
  ],
  "uncertainties": [
    "The AI cannot verify whether the bank account belongs to the landlord from text alone."
  ],
  "disclaimer": "This is an AI-assisted risk review for general information only and is not legal advice."
}
```

Allowed values:

- `contractType`: `HDB` or `PRIVATE`
- `riskLevel`: `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL`
- `clauseChecks[].status`: `PRESENT`, `MISSING`, `UNCLEAR`, or `DIFFERENT`
- `missingClauses[].importance`: `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL`

## Prompt Assembly Template

Use this request shape when calling the AI API:

```text
SYSTEM:
[System Instruction from this document]

REFERENCE_TEMPLATE_SUMMARY:
[Contents of docs/reference/CEA_HDB_TEMPLATE_SUMMARY.md or docs/reference/CEA_PRIVATE_TEMPLATE_SUMMARY.md]

USER_CONTRACT_TEXT:
[User pasted tenancy agreement text]

OUTPUT_REQUIREMENTS:
Return JSON only.
Follow the schema from docs/AI_ANALYSIS_SPEC.md.
Do not include markdown.
If information is not found in the contract, mark it as MISSING or UNCLEAR.
```

## Guardrails

- Do not say a contract is "legally valid" or "legally invalid".
- Do not tell the user to sign.
- Do not tell the user that a landlord or agent is definitely a scammer.
- Say "risk signal", "needs verification", or "not found in the provided text".
- Prefer concrete next actions: verify ownership, request HDB approval, request CEA registration number, confirm payment recipient, request written deposit terms.

