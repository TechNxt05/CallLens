import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    """
    Fast Lexicon & Keyword Sentiment Trajectory Analyzer.
    Optimized for zero-RAM overhead on cloud environments (Render Free Tier 512MB RAM limit).
    """
    def __init__(self):
        self.pos_words = {
            "great", "thank", "thanks", "helpful", "good", "wonderful", "fantastic",
            "perfect", "appreciate", "resolved", "excellent", "happy", "awesome",
            "satisfied", "quick", "best", "kind", "easy", "love", "glad"
        }
        self.neg_words = {
            "bad", "terrible", "issue", "problem", "delayed", "frustrated", "upset",
            "angry", "wrong", "delay", "disappointed", "horrible", "unacceptable",
            "fail", "failed", "broken", "useless", "slow", "error", "charge"
        }

    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of a single text turn using fast lexicon scoring.
        Returns: {label: "positive"|"neutral"|"negative", score: float (-1.0 to 1.0)}
        """
        words = text.lower().split()
        if not words:
            return {"label": "neutral", "score": 0.0, "confidence": 1.0}

        pos_count = sum(1 for w in words if w.strip(".,!?") in self.pos_words)
        neg_count = sum(1 for w in words if w.strip(".,!?") in self.neg_words)

        if pos_count > neg_count:
            score = round(min(1.0, 0.4 + 0.2 * pos_count), 3)
            return {"label": "positive", "score": score, "confidence": 0.9}
        elif neg_count > pos_count:
            score = round(max(-1.0, -0.4 - 0.2 * neg_count), 3)
            return {"label": "negative", "score": score, "confidence": 0.9}
        else:
            return {"label": "neutral", "score": 0.0, "confidence": 0.7}

    def compute_sentiment_trajectory(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze customer sentiment trajectory across turns.
        """
        customer_turns = [t for t in turns if t["role"] == "customer"]
        if not customer_turns:
            return {
                "turn_sentiments": [],
                "start_score": 0.0,
                "end_score": 0.0,
                "delta": 0.0,
                "trajectory_score": 75
            }

        turn_sentiments = []
        for t in customer_turns:
            res = self.analyze_text(t["text"])
            turn_sentiments.append({
                "turn_index": t["turn_index"],
                "text": t["text"],
                "label": res["label"],
                "score": res["score"]
            })

        start_score = turn_sentiments[0]["score"]
        end_score = turn_sentiments[-1]["score"]
        delta = end_score - start_score

        if end_score > 0 and delta >= 0:
            trajectory_score = min(100, int(80 + delta * 20))
        elif end_score >= 0:
            trajectory_score = min(100, int(70 + delta * 15))
        else:
            trajectory_score = max(20, int(50 + delta * 30))

        return {
            "turn_sentiments": turn_sentiments,
            "start_score": round(start_score, 3),
            "end_score": round(end_score, 3),
            "delta": round(delta, 3),
            "trajectory_score": max(0, min(100, trajectory_score))
        }

if __name__ == "__main__":
    analyzer = SentimentAnalyzer()
    print(analyzer.analyze_text("Thank you so much!"))
