import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

CLAIM_KEYWORDS = [
    r"policy", r"refund", r"days?", r"weeks?", r"hours?", r"guarantee",
    r"cost", r"fee", r"charge", r"shipping", r"delivery", r"replacement",
    r"approved", r"status", r"timeline", r"\$\d+", r"\d+\s*business\s*days"
]

class ConsistencyChecker:
    def __init__(self):
        self.nli_pipeline = None
        self._is_initialized = False

    def _init_nli(self):
        if not self._is_initialized:
            try:
                from transformers import pipeline
                logger.info("Loading facebook/bart-large-mnli zero-shot classification pipeline...")
                self.nli_pipeline = pipeline("zero-shot-classification", model="facebook/bart-large-mnli")
            except Exception as e:
                logger.warning(f"BART MNLI model not available ({e}). Using heuristic claim consistency checking.")
                self.nli_pipeline = None
            self._is_initialized = True

    def extract_agent_claims(self, turns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        agent_claims = []
        for t in turns:
            if t["role"] == "agent":
                sentences = re.split(r"(?<=[.!?])\s+", t["text"])
                for s in sentences:
                    s_clean = s.strip()
                    if len(s_clean) > 10 and any(re.search(kw, s_clean, re.IGNORECASE) for kw in CLAIM_KEYWORDS):
                        agent_claims.append({
                            "turn_index": t["turn_index"],
                            "claim_text": s_clean
                        })
        return agent_claims

    def check_consistency(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        self._init_nli()
        claims = self.extract_agent_claims(turns)
        flagged_contradictions = []

        for i in range(len(claims)):
            for j in range(i + 1, len(claims)):
                c1 = claims[i]
                c2 = claims[j]

                # Don't compare claims from the exact same sentence
                if c1["turn_index"] == c2["turn_index"] and c1["claim_text"] == c2["claim_text"]:
                    continue

                if self.nli_pipeline:
                    try:
                        # Check zero-shot contradiction
                        res = self.nli_pipeline(
                            f"{c1['claim_text']} However, {c2['claim_text']}",
                            candidate_labels=["contradiction", "consistent", "neutral"]
                        )
                        labels = res.get("labels", [])
                        scores = res.get("scores", [])

                        if labels and labels[0] == "contradiction" and scores[0] > 0.65:
                            flagged_contradictions.append({
                                "type": "contradiction",
                                "turn": c2["turn_index"],
                                "text": c2["claim_text"],
                                "description": f"Contradiction detected with turn #{c1['turn_index']} ('{c1['claim_text']}') vs turn #{c2['turn_index']} ('{c2['claim_text']}')"
                            })
                    except Exception as e:
                        logger.error(f"NLI pipeline error: {e}")
                else:
                    # Heuristic fallback: detect conflicting numbers/timelines in claims
                    nums1 = set(re.findall(r"\b\d+\b", c1["claim_text"]))
                    nums2 = set(re.findall(r"\b\d+\b", c2["claim_text"]))
                    if nums1 and nums2 and nums1 != nums2 and ("days" in c1["claim_text"].lower() or "days" in c2["claim_text"].lower()):
                        flagged_contradictions.append({
                            "type": "contradiction",
                            "turn": c2["turn_index"],
                            "text": c2["claim_text"],
                            "description": f"Conflicting timeline statement detected between turn #{c1['turn_index']} ('{c1['claim_text']}') and turn #{c2['turn_index']} ('{c2['claim_text']}')"
                        })

        correctness_consistency_score = max(0, 100 - (len(flagged_contradictions) * 25))

        return {
            "correctness_consistency_score": correctness_consistency_score,
            "flagged_contradictions": flagged_contradictions,
            "agent_claims_count": len(claims)
        }

if __name__ == "__main__":
    checker = ConsistencyChecker()
    turns = [
        {"turn_index": 1, "role": "agent", "text": "Refunds usually take 3 to 5 business days."},
        {"turn_index": 3, "role": "agent", "text": "The refund will take 10 business days to reach your account."}
    ]
    print(checker.check_consistency(turns))
