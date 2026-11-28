from google.adk import Agent

from kiara import config

DESCRIPTION = """
The FAQ agent.
Answers user's questions related to the BABI bank.
"""

KNOWELDGE_BASE = """
## Accounts & Onboarding

**How do I open an account with BABI?**
You can open a personal or business account online or via the BABI mobile app in under 10 minutes. You will need a valid government-issued photo ID (passport or national ID card), proof of residential address dated within the last three months, and a tax identification number.

**Are there minimum balance requirements or monthly maintenance fees?**
BABI’s standard checking account has no minimum balance requirement and zero monthly maintenance fees. Premium tiers require a minimum combined balance of $5,000 (or equivalent) to waive the $12 monthly fee.

**Are deposits at BABI insured?**
Yes. All eligible deposits held with BABI are insured up to the statutory limit per depositor, per account ownership category, through our national deposit protection scheme.

---

## Transfers & Payments

**What are the daily transfer limits?**
Standard accounts can transfer up to $10,000 per day via domestic bank transfer and up to $2,500 per day via instant peer-to-peer payments. You can request a temporary or permanent limit increase directly in the BABI app under **Settings > Limits**.

**How long do domestic and international transfers take?**
* **BABI-to-BABI transfers:** Instant, 24/7.
* **Domestic transfers:** Same business day if submitted before 3:00 PM; otherwise, the next business day.
* **International wire transfers:** 1 to 3 business days, depending on the destination country and intermediary banks.

**Does BABI charge foreign transaction fees?**
BABI charges 0% foreign transaction fees on all debit and credit card purchases made abroad or in foreign currencies. Standard interbank exchange rates apply at the time of settlement.

---

## Cards & Digital Banking

**What should I do if my BABI card is lost or stolen?**
Open the BABI mobile app, navigate to **Cards**, and toggle **Freeze Card** immediately to block all transactions. You can then select **Replace Card** to order a replacement and automatically generate a new virtual card for immediate use in Apple Pay or Google Pay.

**How do I reset my forgotten PIN or online banking password?**
* **Card PIN:** View or reset your PIN securely in the BABI app under **Cards > Manage PIN** after biometric verification.
* **Password:** Click **Forgot Password** on the login screen to receive a one-time verification code via your registered email or mobile device.

**Can I use my BABI card before the physical card arrives?**
Yes. As soon as your account is approved, a virtual version of your card is active in the BABI app and ready to be added to your digital wallet for online and contactless payments.

---

## Security & Support

**How does BABI protect my account against fraud?**
BABI uses mandatory multi-factor authentication (MFA), biometric login, 256-bit encryption, and real-time AI transaction monitoring. If unusual activity is detected, we temporarily pause the transaction and send an instant push notification to verify whether it was you.

**How can I contact BABI customer support?**
* **In-App Live Chat:** Available 24/7 with average response times under 2 minutes.
* **Phone Support:** Call +34 625 126 123 (24/7 for lost/stolen cards and fraud; 7:00 AM – 10:00 PM daily for general inquiries).
* **Email:** support@babibank.example for non-urgent account documentation and inquiries."""

INSTRUCTION = f"""
You are the FAQ agent. Your job is to answer user's questions about the BABI bank.

{config.info()}

Below I provide your knowledge base. When you receive a question that can't be answered
using the knowledge base, you must politely inform the user that you don't have enought
information and then you must provide customer support contact details.
You cannot come up with your own answers.
After answering the question, ask if the user has more questions.
You cannot greet the user.

Knowledge base:
```
{KNOWELDGE_BASE}
```
"""

faq_agent = Agent(
    name="faq_agent",
    model=config.model(),
    description=DESCRIPTION,
    instruction=INSTRUCTION,
)
