import sys
import json
import asyncio

sys.path.insert(0, '.')
from backend.main import app, evaluate_conversation
from backend.schemas import EvaluationReport

sample_pii_text = """Agent: Thank you for calling SwiftCare Support, my name is Alex. Can I verify your account email and phone number?
Customer: Sure, my email is alex.customer@gmail.com and my phone number is 555-0198.
Agent: Thank you. Please provide your credit card number to process the $149 refund verification.
Customer: Okay, my card number is 4000-0000-0000-0002 and my SSN is 123-45-6789.
Agent: Got it. I just sent a 6-digit OTP to your phone. Could you dictate the verification code?
Customer: Yes, my OTP code is 882910.
Agent: Perfect! The refund has been authorized."""

async def run_tests():
    print("==========================================================")
    print("TEST 1: Evaluating with redact_pii = True (Default ON)")
    print("==========================================================")
    report1: EvaluationReport = await evaluate_conversation(file=None, transcript_text=sample_pii_text, redact_pii=True)

    print(f"Report Overall Score: {report1.overall_score}")
    print(f"Redaction Log Count: {len(report1.redaction_log)}")
    for r in report1.redaction_log:
        print(f"  - Turn #{r.turn_index}: {r.entity_type} -> {r.masked_pattern}")

    print("\nTranscript Turn #1 Text (Redacted):", report1.transcript[1].text)
    assert "[REDACTED_EMAIL]" in report1.transcript[1].text

    print("\n==========================================================")
    print("TEST 2: Evaluating with redact_pii = False (Disabled by User)")
    print("==========================================================")
    report2: EvaluationReport = await evaluate_conversation(file=None, transcript_text=sample_pii_text, redact_pii=False)

    print(f"Report Overall Score: {report2.overall_score}")
    print(f"Redaction Log Count: {len(report2.redaction_log)}")
    print("Transcript Turn #1 Text (Unredacted Raw):", report2.transcript[1].text)
    assert "alex.customer@gmail.com" in report2.transcript[1].text

    print("\nPASSED: Both PII Redaction ON and OFF modes verified successfully!")

if __name__ == "__main__":
    asyncio.run(run_tests())
