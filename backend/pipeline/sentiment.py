import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    def __init__(self):
        self.pipeline = None
        self._is_initialized = False

    def _init_model(self):
        if not self._is_initialized:
            try:
                from transformers import pipeline
                logger.info("Loading cardiffnlp/twitter-roberta-base-sentiment-latest model...")
                self.pipeline = pipeline(
                    "sentiment-analysis",
                    model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                    tokenizer="cardiffnlp/twitter-roberta-base-sentiment-latest",
                    top_k=None
                )
            except Exception as e:
                logger.warning(f"Transformer sentiment model failed to load ({e}). Using rule-based fallback.")
                self.pipeline = None
            self._is_initialized = True

    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of a single text turn.
        Returns: {label: "positive"|"neutral"|"negative", score: float (normalized -1.0 to 1.0)}
        """
        self._init_model()
        if self.pipeline:
            try:
                results = self.pipeline(text[:512])[0]
                # Label mapping for roberta: positive, neutral, negative
                best = max(results, key=lambda x: x['score'])
                label = best['label'].lower()
                conf = best['score']

                if label == 'positive':
                    num_score = conf
                elif label == 'negative':
                    num_score = -conf
                else:
                    num_score = 0.0

                return {
                    "label": label,
                    "score": round(num_score, 3),
                    "confidence": round(conf, 3)
                }
            except Exception as e:
                logger.error(f"Error running sentiment pipeline: {e}")

        # Rule-based fallback (VADER-style keywords)
        text_lower = text.lower()
        pos_words = ["great", "thank", "thanks", "helpful", "good", "wonderful", "fantastic", "perfect", "appreciate", "resolved"]
        neg_words = ["bad", "terrible", "issue", "problem", "delayed", "frustrated", "upset", "angry", "wrong", "delay", "disappointed"]

        pos_count = sum(1 for w in pos_words if w in text_lower)
        neg_count = sum(1 for w in neg_words if w in text_lower)

        if pos_count > neg_count:
            return {"label": "positive", "score": round(min(1.0, 0.3 + 0.2 * pos_count), 3), "confidence": 0.8}
        elif neg_count > pos_count:
            return {"label": "negative", "score": round(max(-1.0, -0.3 - 0.2 * neg_count), 3), "confidence": 0.8}
        else:
            return {"label": "neutral", "score": 0.0, "confidence": 0.6}

    def compute_sentiment_trajectory(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze sentiment trajectory across customer turns.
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

        # Normalize trajectory score (0 to 100)
        # Positive ending and positive delta -> high trajectory score (80-100)
        # Negative ending -> lower score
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
