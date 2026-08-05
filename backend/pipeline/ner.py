import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class EntityExtractor:
    def __init__(self):
        self.nlp = None
        self._init_spacy()

    def _init_spacy(self):
        try:
            import spacy
            self.nlp = spacy.load("en_core_web_sm")
        except Exception as e:
            logger.warning(f"spaCy model 'en_core_web_sm' not available ({e}). Using regex entity extraction.")
            self.nlp = None

    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        entities = []
        seen = set()

        # 1. Regex layer for domain-specific alphanumeric IDs and quantities
        regex_patterns = [
            ("ORDER_ID", r"\b#?(?:ORD|ORDER)[-_\s]?\d{4,8}\b", re.IGNORECASE),
            ("REF_ID", r"\b(?:RFD|REF|CASE|TICKET)[-_\s]?\d{4,8}\b", re.IGNORECASE),
            ("AMOUNT", r"(?:\$|₹|USD|EUR)\s?\d+(?:\.\d{2})?\b", re.IGNORECASE),
            ("PHONE", r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b"),
            ("OTP", r"\b\d{4,6}\b")
        ]

        for label, pattern, *flags in regex_patterns:
            flag = flags[0] if flags else 0
            for match in re.finditer(pattern, text, flag):
                val = match.group().strip()
                key = (label, val, match.start())
                if key not in seen:
                    seen.add(key)
                    entities.append({
                        "text": val,
                        "label": label,
                        "start": match.start(),
                        "end": match.end(),
                        "source": "regex"
                    })

        # 2. spaCy NER layer
        if self.nlp:
            doc = self.nlp(text)
            for ent in doc.ents:
                # Avoid duplicates with regex
                key = (ent.label_, ent.text.strip(), ent.start_char)
                if not any(e["start"] == ent.start_char for e in entities) and key not in seen:
                    seen.add(key)
                    entities.append({
                        "text": ent.text.strip(),
                        "label": ent.label_,
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "source": "spacy"
                    })

        return entities

    def extract_conversation_entities(self, turns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        all_entities = []
        for t in turns:
            turn_ents = self.extract_entities(t["text"])
            for e in turn_ents:
                e["turn_index"] = t["turn_index"]
                e["role"] = t["role"]
                all_entities.append(e)
        return all_entities

if __name__ == "__main__":
    extractor = EntityExtractor()
    sample = "I ordered headphones under order ORD-98765 for $149 yesterday. My phone is 555-0198."
    print(extractor.extract_entities(sample))
