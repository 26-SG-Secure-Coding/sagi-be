# User Stories

## MVP User

The primary user is an international tenant in Singapore who is not familiar with local tenancy agreement norms.
The first target segment is Korean students studying in Singapore.

## Stories

### US-1: Select Property Type

As a tenant, I want to select whether my contract is for an HDB flat or private residential property, so that the system compares it against the correct CEA template.

Acceptance criteria:

- User can choose `HDB`.
- User can choose `PRIVATE`.
- The selected type controls which reference summary is sent to the AI.

### US-2: Paste Contract Text

As a tenant, I want to paste my tenancy agreement text, so that I can review it even before PDF upload is supported.

Acceptance criteria:

- User can paste contract text.
- Empty text is rejected.
- A PDF or photo can be uploaded instead of pasting. Quote verification does not
  apply on that path, since there is no extracted text to check the quote against.

### US-3: AI Risk Review

As a tenant, I want the system to compare my contract against the selected CEA template, so that I can see missing clauses and risky terms.

Acceptance criteria:

- The system returns a risk score, computed by the backend from the findings rather
  than reported by the model.
- The system lists findings with severity.
- Each finding quotes the sentence it came from, and the quote is checked against the
  submitted text.
- The system gives concrete verification actions.

### US-4: Understand Before Paying

As a tenant, I want a clear recommendation before I pay deposit or rent, so that I can avoid common rental scam situations.

Acceptance criteria:

- The result highlights landlord identity, payment recipient, approval, and deposit risks.
- The result avoids claiming that it is legal advice.
- When the model call fails, the result says so and carries no score, rather than
  showing a number the system did not arrive at.

