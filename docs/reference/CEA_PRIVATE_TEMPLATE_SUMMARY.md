<!--
Author: 김서연
Source branch: feature/clause-analysis
Imported: 2026-08-18
-->

# CEA Private Residential Tenancy Agreement Template Summary

## Reference

Source: Council for Estate Agencies tenancy agreement template for private residential property.

- Official CEA agreements page: https://www.cea.gov.sg/real-estate-professionals/agreements-and-checklists/
- Template version used for MVP: Version 1.4
- Template update date: 12 Aug 2026

This summary is used as the AI comparison reference for `contractType = PRIVATE`.

## Template Structure

The CEA private residential template has these main sections:

1. Schedule
2. Operative Part
3. Annexure A: End of Tenancy Checklist
4. Annexure B: Inventory List
5. Annexure C: Property Condition Report

## Core Schedule Items To Check

The AI should check whether the user contract includes these items:

- Agreement date.
- Address of the premises.
- Type of property and number of bedrooms.
- Landlord name, identity number such as NRIC, passport, FIN or UEN, correspondence address, and contact details.
- Tenant name, identity number such as NRIC, passport, FIN or UEN, correspondence address, and contact details.
- Names and identity details of occupiers allowed to occupy the premises.
- Tenancy period.
- Private residential tenancy term must not be less than three consecutive months.
- Monthly rent amount.
- Rent payment due date.
- First payment date.
- Breakdown of monthly rent, including premises rental, fixtures/furniture/fittings, and maintenance fees if applicable.
- Payment recipient details, including account name, account number, bank, and relevant bank codes.
- Security deposit amount and number of months of rent represented by the deposit.
- Minor repair cap per item per incident.
- Refund of commission terms, if applicable.
- Stamp fee responsibility.
- Furnishing status: unfurnished, partially furnished, or fully furnished.
- Diplomatic or break clause, especially relevant for foreign students and foreign workers.
- Option to renew, if applicable.
- Condition of the premises before handover.
- Items to be done and provided by landlord.
- Special conditions.
- Problem-free period.
- Incorporation of operative part and annexures.
- Landlord signature.
- Tenant signature.
- Witness details.

## Core Operative Part Items To Check

The AI should check whether the user contract covers these areas:

- Premises are used as a private residence.
- Occupancy is limited to the tenant and approved occupiers.
- The number of unrelated persons occupying the premises should not be more than six, subject to the template wording.
- Rent payment obligations.
- Security deposit deduction requires reasonable basis.
- Security deposit deduction requires written notice and a chance to remedy breach.
- Deposit balance is refunded when the tenancy expires or terminates.
- Utilities responsibility.
- Telecommunications responsibility.
- Tenant and occupiers must lawfully reside in Singapore.
- Foreign occupiers must have valid passes or documents.
- Changes in immigration or employment status must be notified.
- Tenant indemnity for immigration or employment status issues.
- No unauthorised occupiers.
- Problem-free period for defects after move-in.
- Minor repair responsibility and cap.
- Landlord responsibility for costs exceeding the minor repair cap when damage is not caused by tenant negligence or wilful default.
- Air-conditioner servicing responsibility and landlord responsibility for breakdowns not caused by tenant negligence.
- Cleaning and upkeep obligations.
- Landlord access by prior appointment at reasonable times.
- Written notice and remedy process for tenant-caused repairs.
- Restrictions on removing items, structural alterations, subletting without consent, dangerous storage, lock changes, pets, smoking, nuisance, and illegal activities.
- Tenant responsibility for authority fines caused by tenant conduct.
- Compliance with management corporation rules where applicable.
- Joint inspection at handover.
- Viewing by prospective tenants or buyers with at least 48 hours prior written notice.
- Landlord obligations for taxes, quiet enjoyment, insurance, payment receipts, and structural maintenance.
- Termination triggers should include procedural protections and proportional consequences (Private §7.2).
  
  ⚠️ Rationale:
  Private §7.2 permits automatic termination and full deposit forfeiture on immigration status change without written notice or cure period. Unlike other breach clauses (§7.1: 14-day notice + remedy period), this provision lacks procedural safeguards and forfeits entire deposit regardless of actual damage or tenant fault. High-Risk if no special condition protects tenant (prior written notice, remedy opportunity, proportional deduction cap).

- Default interest for late rent.
- Suspension of rent if premises become unfit for occupation due to serious damage.
- En-bloc notice and deposit refund where applicable.
- Mortgagee approval where the premises are mortgaged or charged. Verify that lender consent is not required, or obtain written mortgagee approval if the property is financed.
- Applicable Singapore law and dispute resolution.
  
  Detailed check points:
  - Does the contract mandate mediation or arbitration before court proceedings?
  - Is the choice of mediator/arbitrator unilateral (landlord-controlled) or by mutual agreement?
  - Are dispute resolution costs allocated fairly or disproportionately to tenant?
  
  ⚠️ Rationale:
  Private §13.2 requires disputes to proceed through mediation or arbitration first. If mediation body or arbitrator is chosen solely by landlord via special conditions, or if costs favor landlord, this is a Medium-Risk signal. Consider whether tenant retains independent choice or is bound by landlord's unilateral selection.
  
  ℹ️ User guidance: Singapore's Small Claims Tribunal (maximum SGD 20,000) cannot be contractually excluded — this is a mandatory protection under Singapore law regardless of agreement terms. Even if contract mandates arbitration, tenant may still file at Small Claims Tribunal if dispute falls within its jurisdiction.
  
  [Source: https://www.courts.gov.sg/services/dispute-resolution-with-the-courts]
- Special conditions priority.
- Inventory list.
- Property condition report.
- End-of-tenancy conditions.

## Private-Specific High-Risk Signals

The AI should flag these strongly:

- Tenancy period is less than three consecutive months.
- Premises address is incomplete or inconsistent.
- Landlord identity details are missing.
- Tenant is asked to pay before signing or before landlord identity is verified.
- Payment recipient does not appear to be the landlord or a disclosed licensed agent; payment requested to unregistered accounts, personal names, or non-standard methods.
  
  ⚠️ Rationale:
  Frequent scam tactic per SPF/CEA: Perpetrators request payment to personal bank accounts (falsely claiming "secretary's account"), unverified PayNow IDs, accounts bearing names not on the tenancy agreement, or non-standard payment methods. Legitimate landlords and licensed agents receive payment through verified, traceable channels—typically the landlord's name or the disclosed agent's business account.
  
  Red flags: "transfer to my secretary's account," "send via PayNow to [unknown name]," "I'm traveling, send to this personal account," or requests for cryptocurrency/remittance services.
  
  [Source: https://www.cea.gov.sg/consumers/rental-scams/ | https://www.police.gov.sg/media-room/news/20240202_police_advisory_on_rental_scams_involving_the_impersonation_of_property_agents]

- Security deposit can be forfeited without written notice or cure period.
- Deposit refund timing or deduction conditions are missing.
- Contract allows landlord access without prior appointment or reasonable notice.
- Contract omits signatures or witness details.
- Agent identity is not verified; CEA registration details, business card, or listing photos may be spoofed.
  
  ⚠️ Rationale:
  Common scam pattern per SPF Advisory (Feb 2024): Fraudsters impersonate registered property agents by misusing CEA registration numbers, cloning business cards, or reusing legitimate listing photos from CEA database.
  
  Cross-check procedure: (1) Ask agent's name and CEA registration number; (2) Call CEA hotline or check CEA.gov.sg salesperson registry directly; (3) If viewing by video, request business card or photo ID; (4) Verify listing on official CEA portal or official agency website.
  
  See Agent Verification Notes section below for detailed phone/agency cross-check procedure.
  
  [Source: https://www.police.gov.sg/media-room/news/20240202_police_advisory_on_rental_scams_involving_the_impersonation_of_property_agents]

- Inventory list is missing / Property condition report is missing (Private §15-16).
  
  ⚠️ Rationale:
  Official precedent: [2026] SGSCT 16 (JHK v JHL and another, Tribunal Magistrate Jared Kang Chern Wey, 5 June 2026), published on elitigation.sg (Singapore Supreme Court's official judgment portal). PDF verified directly — full case facts confirmed.
  
  Note: The tenancy agreement in that case was NOT the CEA/DPTWG standard template (it used different clause-numbering scheme — cl 2(g), 2(q), 2(ll) etc. rather than the CEA template's Schedule/Operative Part structure). However, the tribunal described its security deposit clause as "stock-standard in short-term leases," so the underlying legal principles apply broadly to Singapore residential tenancies, including those using the CEA template's equivalent inventory list and property condition report provisions.
  
  Case facts: $8,000 security deposit; landlord withheld $2,765; tribunal ultimately found only $1,695 properly deductible (ordering a $1,070 refund). The tenancy agreement contemplated an inventory schedule that was never prepared or signed.
  
  Key finding: The absence of an inventory did NOT simply favor the tenant. It made the landlord's case harder to prove for smaller movable items (a $70 deduction was disallowed for this reason), while larger, obviously-included furniture (a bed and mattress) was still recoverable based on other evidence. The tribunal explicitly stated: "The absence of clarity injured both sides, though in different ways" (para 112).
  
  Practical implication: An inventory list protects BOTH landlord and tenant by establishing an agreed evidentiary baseline — not merely a tenant-protective document. Its absence increases the likelihood and complexity of disputes for both parties, regardless of who ultimately wins.
  
  Classify as High-Risk: Missing inventory documentation is empirically shown to escalate deposit disputes into formal tribunal proceedings.
  
  [Source: https://www.elitigation.sg/gd/s/2026_SGSCT_16]

- Mortgagee approval is not addressed where the contract suggests the property is mortgaged. [Medium-Risk, not High-Risk]
  
  ⚠️ Rationale:
  Mortgaged properties typically require lender (mortgagee) consent for tenancy to be valid under Singapore contract law. Without consent, mortgagee can demand tenant eviction without notice (Hong Leong Finance v Sarah Sim Yin Hua precedent). This is a real legal risk worth verifying in the contract. However, this is NOT a statistically common scam pattern tracked by SPF/CEA official advisories, and functions more as a protective legal safeguard to check rather than a fraud indicator. Classify as Medium-Risk accordingly.
  
  [Source: https://www.cea.gov.sg/consumers/rental-scams/]

- En-bloc termination clause is one-sided and does not mention deposit refund.

## Medium-Risk Signals

- Minor repair cap is missing.
- Problem-free period is missing.
- Utilities responsibility is unclear.
- Stamp fee responsibility is unclear.
- Option to renew is unclear when renewal was promised verbally.
- Diplomatic or break clause is missing for a foreign student, foreign worker, or expat tenant.
- Air-conditioner servicing and breakdown responsibility is unclear.
- Management corporation compliance is missing where the premises appear to be a condominium or strata property.
- Joint inspection procedure is missing.
- Dispute resolution body chosen unilaterally by landlord (e.g., landlord-selected mediator or arbitrator without tenant consent).

## CEA Agent Verification Notes

### Phone Number Matching Limitation

The CEASalespersonInformation.csv database lacks a phone number field, making it impossible to directly cross-check WhatsApp, SMS, or calling numbers against the official CEA registry. Fraudsters frequently provide mobile numbers that do not correspond to any registered agent.

**Mitigation: Agency Headquarters Cross-Check**

Instead of verifying the agent's personal phone, verify through the agent's claimed agency headquarters:

1. Ask the agent: "Which real estate agency do you represent?" (Get the agency name and main office address)
2. Independently locate the agency's official website and official phone number (do NOT use numbers provided by the agent)
3. Call the agency's main office and confirm:
   - Whether the person (by name and ID number) is a current registered salesperson
   - Whether they are actively representing this listing
4. Ask the agency for the agent's official WhatsApp business number (if applicable) — legitimate agencies often provide verified WhatsApp Business profiles
5. Hang up and call back using the official number to verify it matches

**Additional checks:**

- Request the agent's business card and verify it matches the agency's official details (phone, address, logo)
- If viewing by video call, ask the agent to show a physical ID or official business documentation
- For high-value properties, request the CEA registration certificate or ask the agency to send an official email confirming representation

This procedure protects both tenant and landlord: legitimate agents expect these verifications and can easily provide them; scammers often cannot.

