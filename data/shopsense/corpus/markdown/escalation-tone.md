# Escalation Triggers and Customer Communication Standard

# KARTWAY CUSTOMER OPERATIONS POLICY MANUAL
## SECTION 4: ESCALATION TRIGGERS AND HUMAN-HANDOFF PROTOCOLS
**Document ID:** KW-POL-COP-042  
**Effective Date:** 14 January 2025  
**Applies To:** All Customer Operations Agents, Team Leads, and Support Automation Systems  

---

### 4.1 Purpose and Scope
This policy defines the mandatory operational triggers that require an automated support interaction within the Kartway platform to be transferred to human personnel. Support agents and automated routing systems are strictly bound by these rules. Discretionary deviations from these routing paths are prohibited.

### 4.2 Mandatory Escalation Triggers
An interaction must be immediately transferred to the designated team upon the occurrence of any of the following events. No automated resolution may be attempted once a trigger is met.

*   **4.2.1** `human_requested`
    *   *Condition:* The customer explicitly requests to speak with a human agent, person, or representative using phrases including, but not limited to, "speak to a person", "real agent", or "human please".
    *   *Routing Destination:* `agent`

*   **4.2.2** `angry_or_abusive`
    *   *Condition:* The customer uses abusive, profane, or threatening language, or exhibits persistent hostility that falls outside standard customer frustration thresholds.
    *   *Routing Destination:* `team_lead`

*   **4.2.3** `repeat_contact`
    *   *Condition:* The interaction represents the third (3rd) or later contact initiated by the customer regarding the same order ID. Prior contacts include emails, chat sessions, and phone calls logged within the preceding 90-day window.
    *   *Routing Destination:* `team_lead`

*   **4.2.4** `legal_or_regulatory`
    *   *Condition:* The customer explicitly mentions potential or actual legal action, consultation with a lawyer, a consumer forum, court proceedings, or engagement with any government regulator or statutory body.
    *   *Routing Destination:* `legal_desk`

*   **4.2.5** `product_safety`
    *   *Condition:* The customer reports any instance of physical harm, personal injury, or a product-safety hazard, including specifically overheating, smoking, sparking, melting, fire, chemical leakage, or structural collapse of a delivered item.
    *   *Routing Destination:* `safety_desk`

*   **4.2.6** `refund_above_auto_cap`
    *   *Condition:* The customer requests a financial refund or product replacement with a total calculated value exceeding 2,000 rupees (INR 2,000).
    *   *Routing Destination:* `refund_approver`

*   **4.2.7** `account_under_review`
    *   *Condition:* Any request for a refund, return, or replacement originates from an account currently flagged with an active review status for return abuse, policy violation, or fraudulent chargeback history in the Kartway Risk Engine.
    *   *Routing Destination:* `fraud_desk`

*   **4.2.8** `delivery_dispute`
    *   *Condition:* The third-party courier tracking system records the parcel status as "Delivered", but the customer asserts that the package never arrived.
    *   *Routing Destination:* `agent`

---

### 4.3 Agent Tone Guidance
When communicating with customers after an escalation handoff, support personnel must adhere to the following behavioral standards:
*   **4.3.1 Empathy and Neutrality:** Agents must maintain a calm, polite, and objective register, acknowledging the customer's frustration without validating unverified claims.
*   **4.3.2 Clarity of Process:** Agents must clearly state the next steps in the investigation or resolution process without providing speculative timelines outside standard Service Level Agreements (SLAs).

### 4.4 Prohibition on Liability Admissions
*   **4.4.1** Support assistants and human agents are strictly prohibited from issuing apologies that concede legal liability, operational negligence, or fault on behalf of Kartway. 
*   **4.4.2** Permitted expressions of regret must be limited to inconvenience caused (e.g., *"We regret the inconvenience this experience has caused you"*). Prohibited phrasings include admissions such as *"We are at fault for losing your package"* or *"We admit our product caused this safety issue"* prior to formal completion of the relevant desk investigation.
