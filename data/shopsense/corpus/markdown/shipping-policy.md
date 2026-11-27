# Shipping, Delivery and Lost-Parcel Policy

# KARTWAY OPERATIONS MANUAL: SHIPPING, FULFILMENT, AND COURIER DISPUTES
**Document ID:** KW-SOP-402  
**Effective Date:** 1 April 2026  
**Applies To:** All Tier-1 and Tier-2 Customer Operations Agents, Support Leads, and Escalations Specialists  

---

## SECTION 1: DELIVERY SERVICE LEVEL AGREEMENTS (SLAs)

**1.1** Delivery promises are calculated strictly from the calendar date on which the order is successfully placed in the Kartway database. 

**1.2** Metro classifications are determined by the destination postal code according to the Kartway Master Metro Zip File (MMZF-2026). All other postal codes are classified as non-metro.

**1.3** The mandatory delivery windows by service tier and destination type are defined as follows:
* **1.3.1 Express / Metro Address:** Exactly 2 calendar days from the order date.
* **1.3.2 Express / Non-Metro Address:** Exactly 3 calendar days from the order date.
* **1.3.3 Standard / Metro Address:** Exactly 5 calendar days from the order date.
* **1.3.4 Standard / Non-Metro Address:** Exactly 7 calendar days from the order date.
* **1.3.5 Economy / Metro Address:** Exactly 10 calendar days from the order date.
* **1.3.6 Economy / Non-Metro Address:** Exactly 10 calendar days from the order date.

---

## SECTION 2: DELAYED SHIPMENTS AND COMPENSATION LADDER

**2.1** A shipment is formally classified as delayed if and only if the physical delivery scan occurs after the promised delivery date defined in Section 1.

**2.2** If the customer elects to keep the delayed order, compensation shall be issued exclusively as a non-transferable goodwill credit to the customer’s Kartway wallet. Cash refunds are strictly prohibited for retained delayed orders.

**2.3** The compensation ladder for delayed orders kept by the customer is strictly tiered by the duration of the delay beyond the promised date:
* **2.3.1 Delay of 1 to 2 days late:** Standard operational apology issued via email or chat; zero (0) rupee credit.
* **2.3.2 Delay of 3 to 5 days late:** A fixed goodwill credit of 100 rupees applied to the Kartway wallet.
* **2.3.3 Delay of 6 or more days late:** A fixed goodwill credit of 250 rupees applied to the Kartway wallet.

---

## SECTION 3: LOST-IN-TRANSIT DECLARATIONS

**3.1** A shipped order that remains entirely undelivered exactly 10 calendar days after its original promised delivery date shall be automatically declared lost in transit by the system and agent workflow.

**3.2** Upon formal declaration of a lost-in-transit status, the customer is granted the sole right to choose between:
* **3.2.1** A 100% full refund to the original payment source.
* **3.2.2** A zero-cost replacement order of the exact item(s).

**3.3** Resolution authorization under Section 3.2 must adhere strictly to the agent refund/replacement authorization tier limits currently assigned in the Kartway profile matrix.

---

## SECTION 4: DISPUTED "DELIVERED" SCANS

**4.1** When a courier tracking system records a successful "delivered" scan, but the customer asserts non-receipt, the customer must report the dispute to Kartway support within exactly 3 calendar days of the timestamped delivery scan. Reports received after 3 days shall be summarily rejected.

**4.2** Upon receipt of a valid dispute within the 3-day window, a human support agent must open a formal investigation ticket with the respective courier partner. 

**4.3** Under no circumstances shall an automated assistant, AI chatbot, or Tier-0 routing tool resolve a delivery dispute independently. Human agent intervention and manual verification are mandatory for every disputed scan.

**4.4** Courier SLA response times for closed-loop investigations are binding based on the assigned logistics partner:
* **4.4.1 Bluedart:** 2 business days to answer a claim.
* **4.4.2 Delhivery:** 3 business days to answer a claim.
* **4.4.3 Ecom Express:** 3 business days to answer a claim.
* **4.4.4 IndiaPost:** 5 business days to answer a claim.
* **4.4.5 XpressBees:** 4 business days to answer a claim.

---

## SECTION 5: ADDRESS-CHANGE CUTOFFS

**5.1** The delivery address for an existing order can be modified exclusively while the internal order status reads `placed`.

**5.2** Once an order transitions past `placed` (including to `processing`, `manifested`, or `shipped`), address modification is technically and operationally impossible. Agents are prohibited from promising address updates for orders in any status other than `placed`.
