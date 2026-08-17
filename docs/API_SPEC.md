# API Spec

## MVP Endpoint

### POST `/api/analyze`

Analyzes a pasted tenancy agreement against the selected CEA template summary.

## Request

```json
{
  "contractType": "HDB",
  "contractText": "Full user tenancy agreement text..."
}
```

Allowed `contractType` values:

- `HDB`
- `PRIVATE`

## Server Behavior

1. Validate `contractType`.
2. Validate that `contractText` is not empty.
3. Load the matching reference summary:
   - `HDB`: `docs/reference/CEA_HDB_TEMPLATE_SUMMARY.md`
   - `PRIVATE`: `docs/reference/CEA_PRIVATE_TEMPLATE_SUMMARY.md`
4. Assemble the prompt using `docs/AI_ANALYSIS_SPEC.md`.
5. Call the AI API.
6. Parse JSON response.
7. Return JSON to frontend.

## Response

```json
{
  "contractType": "HDB",
  "riskScore": 72,
  "riskLevel": "HIGH",
  "summary": "The agreement is missing landlord identity details and has unclear deposit deduction terms.",
  "keyDecision": "Do not pay yet. Verify landlord identity and deposit terms first.",
  "findings": [],
  "missingClauses": [],
  "clauseChecks": [],
  "safePoints": [],
  "uncertainties": [],
  "disclaimer": "This is an AI-assisted risk review for general information only and is not legal advice."
}
```

## MVP Error Cases

- Empty contract text: return `400`.
- Unsupported contract type: return `400`.
- AI API failure: return `502` with a user-friendly message.
- AI returns invalid JSON: return `502` and log the raw model output for debugging.

