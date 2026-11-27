# Category Policy Addendum: Sports & Outdoors

# KARTWAY OPERATIONAL POLICY MANUAL
## ADDENDUM SO-04: SPORTS & OUTDOORS CATEGORY RULES
**Effective Date:** 14 January 2026  
**Applies To:** All Tier-1 and Tier-2 Customer Operations Agents handling Kartway Marketplace transactions in the Sports & Outdoors category.

---

### SO-04.1 Return Window
1.1. The standard return window for all items listed under the Sports & Outdoors category is exactly 30 calendar days from the confirmed delivery date.  
1.2. No extensions, grace periods, or manager overrides shall be applied beyond the 30-day window, aligning with system parameter `SO_RETURN_WINDOW_DAYS = 30`.  
1.3. Return requests initiated on day 31 post-delivery or later shall be automatically rejected by the support console.

### SO-04.2 Condition Requirements & Change of Mind
2.1. Items returned due to a change of mind must be in resalable condition, subject to agent inspection upon receipt at the Kartway fulfillment center.  
2.2. An opened item returned for a change of mind carries a mandatory restocking fee of 12% of the total amount paid by the customer, enforced via system rule `SO_RESTOCK_FEE_PCT = 12`.  
2.3. The return pickup fee for a change of mind return is exactly 99 rupees, which shall be deducted directly from the final refund amount in accordance with rule `SO_COMT_PICKUP_FEE_INR = 99`.

### SO-04.3 Original Packaging
3.1. Original manufacturer packaging is not mandatory for returns within the Sports & Outdoors category.  
3.2. Agents shall not penalize, reject, or reduce refunds for customers who return items without their original boxes, tags, or protective sleeves, provided the item itself meets condition requirements under clause 2.1.

### SO-04.4 Damaged, Wrong, or Defective Items
4.1. Any item received in a damaged, incorrect, or defective state must be reported by the customer within 30 days of delivery (`SO_DEFECT_REPORT_WINDOW = 30`).  
4.2. Validated claims for damaged, wrong, or defective items shall be refunded in full.  
4.3. No restocking fees, return pickup fees, or packaging penalties shall be assessed on damaged, wrong, or defective returns (`SO_DEFECT_FEE_INR = 0`, `SO_DEFECT_RESTOCK_PCT = 0`).

### SO-04.5 Hazardous and Perishable Handling Rules
5.1. **Protective Gear:** Helmets, climbing harnesses, pads, and all other designated protective gear are strictly non-returnable and shall not be accepted back once they have been used or worn.  
5.2. **Fuels:** Gas canisters, liquid camping fuel, white gas, and pressurized containers of any kind are classified as hazardous materials and are entirely non-returnable under all circumstances (`SO_HAZMAT_NON_RETURNABLE = TRUE`). Agents must instruct customers to dispose of unwanted fuel in accordance with local municipal waste regulations; return shipping labels shall not be generated for these items.

### SO-04.6 Warranty Position
6.1. Products within the Sports & Outdoors category do not carry a blanket category-level warranty.  
6.2. Warranty coverage is strictly determined by the specific warranty period explicitly displayed on the product’s individual listing page at the time of purchase.  
6.3. Valid warranty durations are limited to one of the following exact terms: 0 months (none), 6 months, 12 months, or 24 months (`SO_VALID_WARRANTY_MONTHS = [0, 6, 12, 24]`).  
6.4. The warranty period countdown begins strictly on the confirmed delivery date recorded in the Kartway logistics database.
