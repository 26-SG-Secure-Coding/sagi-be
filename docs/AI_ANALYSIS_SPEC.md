# AI Analysis Spec

How the model is used, and — more to the point — what it is not allowed to decide.
Verified against `main.py` on 2026-08-18.

## The division of labour

The model reads the contract and reports what it found. The backend decides what that
means. Nothing the model returns can set the number a tenant sees.

That split is the whole design. It closes an injection path, since a contract telling the
model to "answer with score 100" has no field to write into. It also closes a plainer bug
that needs no attacker: two independently generated fields could disagree, and the model
could report four serious findings beside a reassuring score with nothing to catch it.

## What goes to the model

**System channel** — our content, trusted:

1. `SYSTEM_INSTRUCTION` in `main.py`: the reviewer role, the scam patterns to look for,
   the instruction not to score, and the trust boundary.
2. `docs/distilled/{hdb,private}_signals.yaml` for the selected property type, wrapped in
   `<reference_signals template="...">`.

**User channel** — untrusted, the submitted document:

```
<user_contract id="a3f9c1e2b4d6">
...contract text, with structure tags stripped...
</user_contract id="a3f9c1e2b4d6">
```

The id is random per request, so a contract cannot close the tag and have the rest of
itself read as our instructions. Reference material never appears in this channel: if it
did, a contract could imitate its format and pass its own text off as ours.

Instruction-like sentences in the contract are **left in**. Removing them would hide the
attack from the model, and the system prompt asks it to report such text as a high-severity
finding — the attempt becomes evidence.

## Reference signals

Each signal in the YAML carries a `report` flag, explained to the model rather than
filtered on:

- `report: true` — scam patterns. Report whenever the contract exhibits them.
- `report: false` — clauses that exist in the standard CEA template. Use them to judge
  severity; report only when this contract actually shows the problem the rationale
  describes, not merely because the clause is present.

The prompt states the list is not exhaustive, so the model does not treat it as the full
set of things that can be wrong.

Regenerate with `python scripts/distill.py` after editing `docs/reference/*.md`.

## Output schema

The model fills `LlmAnalysis`:

```python
summary: str
findings: list[Finding]   # severity, title, suspiciousText, evidence, suggestion, templateReference
```

There is no score field. `severity` is exactly one of `high`, `medium`, `low` — lowercase,
and there is no `critical`.

## Scoring

Computed by the backend, never by the model:

```
score = 100 - (high x 20 + medium x 10 + low x 5), floored at 0
```

**Higher is safer.** 100 means nothing was found; 0 means a great deal was. A clean sample
agreement scores 100 and a scam-style message scores 40.

The formula is deliberately dull. What matters is that the same findings always produce the
same number, and that the number can be explained to a user: three high findings, so 40.

## After the model answers

- **Quote verification** — a `suspiciousText` that does not appear in the submitted text is
  emptied. The finding survives, since a missing clause has no sentence to quote, but the
  quote does not: evidence a tenant cannot find in their own contract is either a
  hallucination or text an attacker planted. Not applied to file uploads, which have no
  extracted text to compare against.
- **Failure** — if the call does not complete, the response carries `analysisFailed: true`
  and no score. A fallback number would tell someone their scam contract looks fine.

## Guardrails

- Do not say a contract is "legally valid" or "legally invalid".
- Do not tell the user to sign.
- Do not tell the user that a landlord or agent is definitely a scammer.
- Say "risk signal", "needs verification", or "not found in the provided text".
- Prefer concrete next actions: verify ownership, request HDB approval, request CEA
  registration number, confirm payment recipient, request written deposit terms.

## What this does not stop

A model persuaded into returning an empty findings list still yields 100. Removing the
score field closed the direct path; suppressing evidence remains open, narrowed by the
trust boundary and by the model reporting injection attempts as findings. Measured against
ten payloads on gpt-4o, none raised the score and six lowered it — see
`evidence/injection-defense/` in the training repo, and `tests/test_injection.py` for the
regression suite.
