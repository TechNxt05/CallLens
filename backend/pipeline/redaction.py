import re
import logging
from typing import List, Dict, Any, Tuple

logger = logging.getLogger(__name__)

def is_luhn_valid(card_str: str) -> bool:
    digits = [int(c) for c in card_str if c.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    checksum = 0
    reverse_digits = digits[::-1]
    for i, digit in enumerate(reverse_digits):
        if i % 2 == 1:
            double = digit * 2
            checksum += double - 9 if double > 9 else double
        else:
            checksum += digit
    return checksum % 10 == 0

class PIIRedactor:
    def __init__(self):
        pass

    def redact_text(self, text: str) -> Tuple[str, List[Dict[str, Any]]]:
        """
        Redact PII from a text string.
        Returns: (redacted_text, redaction_log_entries)
        """
        redaction_logs = []
        redacted_text = text

        # 1. Email Addresses
        email_matches = list(re.finditer(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", redacted_text))
        for match in email_matches:
            email_val = match.group()
            redacted_text = redacted_text.replace(email_val, "[REDACTED_EMAIL]")
            redaction_logs.append({
                "entity_type": "EMAIL_ADDRESS",
                "masked_pattern": "[REDACTED_EMAIL]"
            })

        # 2. SSN Numbers (XXX-XX-XXXX)
        ssn_matches = list(re.finditer(r"\b\d{3}-\d{2}-\d{4}\b", redacted_text))
        for match in ssn_matches:
            ssn_val = match.group()
            redacted_text = redacted_text.replace(ssn_val, "[REDACTED_SSN]")
            redaction_logs.append({
                "entity_type": "SSN",
                "masked_pattern": "[REDACTED_SSN]"
            })

        # 3. Credit Card Numbers (13-19 digits with Luhn algorithm check)
        card_matches = list(re.finditer(r"\b(?:\d[ -]?){13,19}\b", redacted_text))
        for match in card_matches:
            raw_val = match.group()
            digits_only = re.sub(r"\D", "", raw_val)
            if is_luhn_valid(digits_only):
                redacted_text = redacted_text.replace(raw_val, "[REDACTED_CARD]")
                redaction_logs.append({
                    "entity_type": "CREDIT_CARD",
                    "masked_pattern": "[REDACTED_CARD]"
                })

        # 4. OTP / Verification Passcodes (4-8 digits near OTP/code/pin keywords)
        otp_matches = list(re.finditer(r"\b(?:otp|code|pin|verification|passcode)\b.{0,25}?\b(\d{4,8})\b", redacted_text, re.IGNORECASE))
        for match in otp_matches:
            otp_val = match.group(1)
            if otp_val in redacted_text and not otp_val.startswith("[REDACTED"):
                redacted_text = redacted_text.replace(otp_val, "[REDACTED_OTP]", 1)
                redaction_logs.append({
                    "entity_type": "OTP_CODE",
                    "masked_pattern": "[REDACTED_OTP]"
                })

        # 5. Phone Numbers (7-11 digits domestic/international)
        phone_matches = list(re.finditer(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b|\b\d{3}[-.\s]\d{4}\b", redacted_text))
        for match in phone_matches:
            phone_val = match.group()
            if not phone_val.startswith("[REDACTED") and phone_val in redacted_text:
                redacted_text = redacted_text.replace(phone_val, "[REDACTED_PHONE]")
                redaction_logs.append({
                    "entity_type": "PHONE_NUMBER",
                    "masked_pattern": "[REDACTED_PHONE]"
                })

        return redacted_text, redaction_logs

    def redact_transcript(self, turns: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Redact list of conversation turns.
        Returns: (redacted_turns, complete_redaction_log)
        """
        redacted_turns = []
        full_redaction_log = []

        for turn in turns:
            turn_copy = dict(turn)
            orig_text = turn_copy.get("text", "")
            red_text, logs = self.redact_text(orig_text)

            turn_copy["text"] = red_text
            redacted_turns.append(turn_copy)

            for item in logs:
                item["turn_index"] = turn.get("turn_index", 0)
                full_redaction_log.append(item)

        return redacted_turns, full_redaction_log
