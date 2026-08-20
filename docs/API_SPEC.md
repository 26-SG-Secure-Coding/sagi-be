# API Spec

Describes what the service actually accepts and returns. Verified against `main.py`
and a live call on 2026-08-18.

## Endpoint

### POST `/api/analyze-contract`

Reviews a tenancy agreement against the distilled CEA signals for the selected
property type.

Requires `Authorization: Bearer <Google ID token>`. The token comes from Google
sign-in in the browser and is verified on every request against `GOOGLE_CLIENT_ID`;
there is no server-side session or user table. A rejected token is a 401, which
the frontend treats as a sign-out rather than a generic error.

This replaced a shared secret that was compiled into the frontend bundle, where
anyone could read it out of the page and call the endpoint themselves.

Rate limited per client IP, default `10/minute` (`ANALYZE_RATE_LIMIT`).

## Request

`multipart/form-data`, not JSON — the endpoint accepts a file upload.

| Field | Required | Notes |
|---|---|---|
| `propertyType` | yes | `hdb` or `private`, lowercase |
| `contractText` | one of the two | Pasted agreement text |
| `file` | one of the two | PDF or image, 20 MB cap |

Supplying neither `contractText` nor `file` is a `400`.

## Response

```json
{
  "score": 40,
  "summary": "The agreement requires payment before viewing and routes the deposit to a third party.",
  "findings": [
    {
      "id": "finding-0",
      "severity": "high",
      "title": "Payment directed to personal account",
      "suspiciousText": "You can PayNow to 8123 4567, this is my personal assistant Jasmine.",
      "evidence": "The deposit is routed to someone other than the named landlord.",
      "suggestion": "Confirm the account holder matches the landlord on the agreement before transferring.",
      "templateReference": "hdb_payment_recipient"
    }
  ],
  "analysisFailed": false
}
```

### Fields

- `score` — 0 to 100, higher is safer. **Computed by the backend**, not by the model:
  `100 - (high x 20 + medium x 10 + low x 5)`, floored at 0. The model's response schema
  has no score field, so a contract cannot instruct its way to a clean result. `null`
  when `analysisFailed` is true.
- `summary` — one or two sentences, written by the model.
- `findings` — risk items. `severity` is one of `high`, `medium`, `low`. `suspiciousText`
  is verified to appear in the submitted text; a quote that does not is emptied rather
  than shown, so evidence stays traceable to the document the tenant holds. Quote
  verification does not apply to file uploads, which have no extracted text to check against.
- `analysisFailed` — true when the model call did not complete. Defaults to false, so a
  client that ignores the field still works.

## Error cases

| Case | Status | Body |
|---|---|---|
| Missing or wrong bearer token | 401 | `detail` |
| Neither text nor file | 400 | `detail` |
| `propertyType` not `hdb`/`private` | 422 | FastAPI validation error |
| File over 20 MB | 413 | `detail` |
| Rate limit exceeded | 429 | slowapi error |
| Model call failed | **200** | `score: null`, `analysisFailed: true` |

The last row is deliberate. A `502` loses the page during a demo, and a fallback score
would tell someone their scam contract looks fine — so the response says the analysis
did not run and carries no verdict. Provider exception text stays in the log; it
carries model names and organisation ids.

## Reference material

The prompt carries `docs/distilled/{hdb,private}_signals.yaml` for the selected property
type, in the system channel. The contract goes in the user channel inside a
`<user_contract id="...">` tag whose id changes per request, with structure tags stripped
from the user text. Trusted and untrusted content never share a container.

Regenerate the YAML from the markdown summaries with `python scripts/distill.py`.
