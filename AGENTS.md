# AGENTS.md

## Project Goal

Build a 2-day MVP for a Singapore rental scam prevention service.
The product helps international tenants, especially Korean students in Singapore, review tenancy agreements before signing or paying money.

The MVP compares a user's tenancy agreement text against CEA-provided tenancy agreement template summaries for:

- HDB flats
- Private residential properties

## Product Positioning

This is an AI-assisted rental contract risk review tool, not a legal advice product.
The app should explain risk signals in plain language and recommend what the tenant should verify before signing or paying.

## Source of Truth

Use the official CEA tenancy agreement templates as the reference material.

- CEA agreements page: https://www.cea.gov.sg/real-estate-professionals/agreements-and-checklists/
- HDB template: `docs/reference/CEA_HDB_TEMPLATE_SUMMARY.md`
- Private residential template: `docs/reference/CEA_PRIVATE_TEMPLATE_SUMMARY.md`

Reference version used for the MVP:

- Tenancy agreement template for HDB flats, Version 1.4, updated 12 Aug 2026
- Tenancy agreement template for private residential property, Version 1.4, updated 12 Aug 2026

## MVP Scope

Implement the simplest demo flow first:

1. User selects contract type: `HDB` or `PRIVATE`.
2. User pastes tenancy agreement text.
3. Backend sends the user contract text, the matching CEA template summary, and the AI analysis instructions to an AI API.
4. AI returns structured JSON.
5. UI displays risk level, score, findings, missing clauses, and recommended tenant actions.

## Non-Goals

- No production-grade legal advice.
- No automatic legal rewriting.
- No user account system.
- No payment system.
- No required test-code work for the MVP unless explicitly requested.
- PDF upload and OCR are optional follow-up features after the text-input flow works.

## AI Analysis Rules

Follow `docs/AI_ANALYSIS_SPEC.md` when implementing any AI call.

The AI must:

- Compare the user contract against the selected CEA template summary.
- Return JSON only.
- Avoid inventing laws, facts, clause numbers, or missing text.
- Mark uncertainty explicitly.
- Include a disclaimer that the result is not legal advice.
- Focus on tenant-facing scam and unfair-term risk.

## Development Priority

1. Working end-to-end demo.
2. Stable AI prompt and JSON response.
3. Clear tenant-facing explanations.
4. Simple UI.
5. PDF upload only if time remains.

