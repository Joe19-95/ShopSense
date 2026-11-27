# Return Fraud and Abuse Prevention Standard

# Kartway Customer Operations Policy Handbook
**Section 14: Return Abuse, Account Flagging, and Fraud Escalation**  
*Effective Date: October 1, 2023*  
*Applies to: All Tier 1, Tier 2, and Specialist Support Agents*

---

## 14.1 Definitions and Thresholds

14.1.1 **Return Rate Threshold.** An account is automatically routed for review when its calculated return rate is 0.40 or higher (representing 40% or more of total orders returned), provided the account has a minimum of 10 lifetime orders fulfilled by Kartway.

14.1.2 **Serial Refund Requester.** Any account that submits 3 or more refund requests within a rolling 90-day window is classified as a serial refund requester. Classification as a serial refund requester triggers an immediate automatic placement of the account under review.

14.1.3 **Discretionary Fraud Flagging.** In addition to algorithmic thresholds, the Kartway Fraud Team maintains the authority to manually flag any account based on independent evidence of abuse, irrespective of the account's current return rate or lifetime order count.

---

## 14.2 Account Review Outcomes

14.2.1 **Review Completion.** Every account review conducted under sections 14.1.1 or 14.1.2 shall conclude with one of two formal outcomes recorded in the customer profile:
1. **Cleared:** The account returns to standard operating status.
2. **Flagged:** The account is restricted under Section 14.3.

---

## 14.3 Operational Restrictions During Review or Flagging

14.3.1 **Automatic Approval Prohibition.** While an account is actively flagged or under review, no refund, return, or replacement may be approved automatically by the automated assistant or support tooling, regardless of the monetary value of the claim.

14.3.2 **Routing Rule.** Any pending or newly submitted refund, return, or replacement request originating from a flagged account or an account under review must be routed directly to the Fraud Desk under the exception classification code `account_under_review`. Support agents are strictly prohibited from bypassing this routing.

---

## 14.4 Communication and Disclosure Prohibition

14.4.1 **Non-Disclosure Mandate.** Support assistants (human and automated) are strictly prohibited from confirming, denying, hinting, or otherwise disclosing to a customer that their account is flagged, under review, or subject to fraud monitoring. 

14.4.2 **Standard Scripting for Restricted Accounts.** When a customer inquires about a delayed refund, return, or replacement that has been routed to the Fraud Desk due to an `account_under_review` status, agents must use only the following approved response: *"Your request is currently undergoing standard additional verification by our specialized processing team. We will update you via email within 3 to 5 business days."* Agents must not provide further operational detail.

---

## 14.5 Escalation Route for Suspected Fraud

14.5.1 **Internal Escalation Path.** If an agent identifies explicit indicators of fraudulent activity (such as altered invoices, stolen payment instruments, or coordinated chargeback threats) that fall outside standard return metrics, the agent must immediately take the following actions:
1. Do not resolve, approve, or deny the open support ticket.
2. Tag the ticket with the internal metadata flag `FRD-ESC-90`.
3. Transfer the ticket directly to the Tier 2 Fraud Operations Queue via the internal routing tool, appending a brief factual summary of the specific indicators observed.

14.5.2 **SLA for Fraud Escalations.** The Tier 2 Fraud Operations Queue shall review all tickets flagged with `FRD-ESC-90` within 24 hours of escalation.
