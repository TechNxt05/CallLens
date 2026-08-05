import sys
import json
sys.path.insert(0, '.')

from backend.pipeline.redaction import PIIRedactor
from backend.pipeline.merge import parse_text_transcript

raw_pii_transcript = """Agent: Thank you for calling SwiftCare Support, my name is Alex. Can I verify your account email and phone number?
Customer: Sure, my email is alex.customer@gmail.com and my phone number is 555-0198.
Agent: Thank you. Please provide your credit card number to process the $149 refund verification.
Customer: Okay, my card number is 4000-0000-0000-0002 and my SSN is 123-45-6789.
Agent: Got it. I just sent a 6-digit OTP to your phone. Could you dictate the verification code?
Customer: Yes, my OTP code is 882910.
Agent: Perfect! The refund has been authorized."""

print("==========================================================")
print("PHASE 6 AUDIT: PII REDACTION TEST")
print("==========================================================")

turns = parse_text_transcript(raw_pii_transcript)
redactor = PIIRedactor()
redacted_turns, redaction_logs = redactor.redact_transcript(turns)

print("\n--- ORIGINAL TRANSCRIPT (BEFORE REDACTION) ---")
for t in turns:
    print(f"Turn #{t['turn_index']} [{t['role'].upper()}]: {t['text']}")

print("\n--- REDACTED TRANSCRIPT (AFTER REDACTION) ---")
for t in redacted_turns:
    print(f"Turn #{t['turn_index']} [{t['role'].upper()}]: {t['text']}")

print("\n--- REDACTION LOG (AUDIT RECORD) ---")
print(json.dumps(redaction_logs, indent=2))
