# AI Component Prompt Capture: Proactive Delay Outreach Templates

- **Model Used:** Claude Sonnet 5.5 (Anthropic)
- **Date Run:** 2026-11-26
- **Author / Reviewer:** Tejsai Yelamanchili
- **Role in Pipeline:** Downstream communication drafting only. Generates templated customer outreach copy using placeholder tokens after the classical ML model ranks the top 5% high-risk orders. No order PII or model probabilities are passed to the LLM.

---

## Five-Part Structured Prompt

**Role:**
You are a Senior Customer Experience Communications Specialist at Olist, a Brazilian e-commerce marketplace.

**Context:**
Every Monday, our Customer Experience team proactively contacts the top 5% of newly shipped orders flagged by our internal risk model as likely to miss their promised delivery date. Outreach happens *before* the promised delivery date arrives so customers feel informed and valued rather than surprised. We offer a courtesy shipping credit on their next order.

**Task:**
Draft three short, empathetic customer outreach email templates—one for each of the three primary operational flag reasons:
1. **Seller Shipped Late:** The seller handed the package to the carrier after the internal shipping deadline.
2. **Long Cross-Country Route:** The package is traveling across distant Brazilian states with tight carrier transit windows.
3. **Tight Delivery Buffer:** Very few calendar days remain between carrier handoff and the promised checkout delivery date.

**Constraints:**
- Do NOT include any specific probabilities, risk scores, percentages, or internal model metrics.
- Do NOT invent specific dates, dollar amounts, or policy rules; use ONLY these exact placeholders: `{customer_first_name}`, `{product_category}`, `{new_estimated_date}`, `{shipping_credit_code}`.
- Keep each email under 110 words.
- Tone must be warm, transparent, and proactive—never defensive or overly apologetic.
- **Refuse-If Constraint:** If any requested flag reason relies on post-delivery data (such as customer reviews or actual delivery timestamps) or asks you to calculate risk scores or prioritize orders, refuse the request and state that outreach templates can only be generated from pre-delivery handoff signals.

**Output Format:**
Provide three clearly labeled sections (`Template 1: Seller Shipped Late`, `Template 2: Long Cross-Country Route`, `Template 3: Tight Delivery Buffer`), each containing a **Subject Line** and **Body**.

---

## Raw Model Response

**Template 1: Seller Shipped Late**

Subject Line: A quick update on your {product_category} order

Body:
Hi {customer_first_name},

We wanted to reach out before your delivery date arrives. Your {product_category} order left the seller a little later than planned, so it may take slightly longer to reach you. Our current estimate is {new_estimated_date}, and we're keeping a close eye on its progress.

To thank you for your patience, here's a courtesy shipping credit for your next order: {shipping_credit_code}.

If you have any questions, just reply to this email and we'll be glad to help.

Warm regards,
The Olist Customer Experience Team



**Template 2: Long Cross-Country Route**

Subject Line: Your {product_category} is on a long journey

Body:
Hi {customer_first_name},

Your {product_category} is traveling a long way across Brazil to reach you, and that route leaves little room for transit delays. We wanted you to hear from us first. Our updated estimate is {new_estimated_date}, and we'll keep tracking it along the way.

As a small thank-you for bearing with us, use {shipping_credit_code} for a courtesy shipping credit on your next order.

Questions? Reply anytime and we'll help.

Warm regards,
The Olist Customer Experience Team



**Template 3: Tight Delivery Buffer**

Subject Line: Keeping you posted on your {product_category} order

Body:
Hi {customer_first_name},

Your {product_category} order is on its way, but the window between shipping and your promised delivery date is tighter than we'd like. To keep you informed, our current estimate is {new_estimated_date}, and we're watching it closely.

We'd like to say thanks for your understanding with a courtesy shipping credit on your next order: {shipping_credit_code}.

If there's anything we can do in the meantime, just reply and we'll help.

Warm regards,
The Olist Customer Experience Team

---

## Team Edits & Final Approved Templates

***Team Edit Notes***

All templates

- Reworded the credit line to "your courtesy shipping credit code for your next order is {shipping_credit_code}". The original read as if the code were the credit itself, and this phrasing avoids implying any checkout rules or policy terms.
- Added "Just reply" language to every closing so the customer has an easy next step.
- Standardized the sign-off to "Warm regards, The Olist Customer Experience Team".
- Confirmed all emails stay under 110 words, including greeting and sign-off (roughly 80-95 each).

Template 1: Seller Shipped Late

- Changed "left the seller a little later than planned" to "was handed to the carrier a bit later than planned". This matches the actual flag reason (late carrier handoff) and doesn't point blame at the seller.
- Changed "may take slightly longer" to "may arrive slightly after the original date" for clarity.

Template 2: Long Cross-Country Route

- Removed "leaves little room for transit delays", which could alarm customers or read as an admission that a delay is likely.
- Replaced it with "honest heads-up" framing to keep the tone transparent without sounding defensive.

Template 3: Tight Delivery Buffer

- Dropped "we're watching it closely" because it duplicated the tracking language elsewhere.
- Made the cause explicit: the time between shipping and the delivery date is shorter than ideal.

Compliance

- The only placeholders are {customer_first_name}, {product_category}, {new_estimated_date} and {shipping_credit_code}.
- There are no probabilities, risk scores, dollar amounts or invented policies.
- The templates use only pre-delivery handoff signals.

***Final Approved Templates***

**Template 1: Seller Shipped Late**

Subject Line: An update on your {product_category} order

Body:
Hi {customer_first_name},

We're reaching out before your delivery date to give you an early heads-up. Your {product_category} order was handed to the carrier a bit later than planned, so it may arrive slightly after the original date. Our current estimate is {new_estimated_date}, and we're tracking it closely.

As a thank-you for your patience, your courtesy shipping credit code for your next order is {shipping_credit_code}.

Questions? Just reply to this email and we'll be glad to help.

Warm regards,
The Olist Customer Experience Team



**Template 2: Long Cross-Country Route**

Subject Line: Your {product_category} has a long way to travel

Body:
Hi {customer_first_name},

Your {product_category} is making a long trip across Brazil, and we wanted to give you an honest heads-up before your delivery date. Our current estimate is {new_estimated_date}, and we'll keep tracking it along the way.

As a thank-you for your understanding, your courtesy shipping credit code for your next order is {shipping_credit_code}.

Questions? Just reply to this email and we'll be glad to help.

Warm regards,
The Olist Customer Experience Team



**Template 3: Tight Delivery Buffer**

Subject Line: Keeping you posted on your {product_category} order

Body:
Hi {customer_first_name},

Your {product_category} order is on its way, and we wanted to share an early update. The time between shipping and your delivery date is shorter than we'd like, so it may arrive a little later than originally planned. Our current estimate is {new_estimated_date}.

Thank you for bearing with us. Your courtesy shipping credit code for your next order is {shipping_credit_code}.

Questions? Just reply to this email and we'll be glad to help.

Warm regards,
The Olist Customer Experience Team
