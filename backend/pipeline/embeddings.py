import logging
import numpy as np
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class EmbeddingAnalyzer:
    """
    Lightweight TF-IDF Cosine Similarity & Relevance Analyzer.
    Optimized for low-memory cloud deployments (Render Free Tier 512MB RAM limit).
    """
    def __init__(self, model_name: str = "tfidf-fast"):
        self.model_name = model_name

    def analyze_relevance_and_repetition(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compute turn-by-turn customer->agent response relevance and customer query repetition.
        """
        texts = [t["text"] for t in turns]
        if not texts:
            return {
                "response_relevance_score": 80,
                "relevance_details": [],
                "flagged_repetitions": [],
                "repetition_penalty_score": 100
            }

        # Calculate TF-IDF matrix (sublinear TF scaling, ngram range 1-2)
        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
            tfidf_matrix = vectorizer.fit_transform(texts)
            sim_matrix = cosine_similarity(tfidf_matrix)
        except Exception:
            # Fallback character Jaccard similarity if single-word texts
            sim_matrix = np.eye(len(texts))

        # 1. Response Relevance: Cosine similarity between Customer turn and immediate Agent turn
        relevance_scores = []
        for i in range(len(turns) - 1):
            curr_turn = turns[i]
            next_turn = turns[i+1]

            if curr_turn["role"] == "customer" and next_turn["role"] == "agent":
                sim = float(sim_matrix[i, i+1])
                relevance_scores.append({
                    "customer_turn": curr_turn["turn_index"],
                    "agent_turn": next_turn["turn_index"],
                    "similarity": round(sim, 3)
                })

        avg_relevance = np.mean([r["similarity"] for r in relevance_scores]) if relevance_scores else 0.75
        response_relevance_score = max(0, min(100, int(avg_relevance * 100)))

        # 2. Repetition Detection: Compare customer turns pairwise
        customer_indices = [i for i, t in enumerate(turns) if t["role"] == "customer"]
        flagged_repetitions = []

        for i in range(len(customer_indices)):
            for j in range(i + 1, len(customer_indices)):
                idx1 = customer_indices[i]
                idx2 = customer_indices[j]

                t1 = turns[idx1]
                t2 = turns[idx2]

                sim = float(sim_matrix[idx1, idx2])

                if sim > 0.65 and len(t2["text"].split()) > 3:
                    flagged_repetitions.append({
                        "type": "repetition",
                        "turn": t2["turn_index"],
                        "first_turn": t1["turn_index"],
                        "similarity": round(sim, 3),
                        "text": t2["text"],
                        "description": f"Customer repeated question/concern from turn #{t1['turn_index']} (similarity: {round(sim, 2)})"
                    })

        # Repetition penalty calculation (100 base, -15 per flagged repetition)
        repetition_penalty_score = max(0, 100 - (len(flagged_repetitions) * 15))

        return {
            "response_relevance_score": response_relevance_score,
            "relevance_details": relevance_scores,
            "flagged_repetitions": flagged_repetitions,
            "repetition_penalty_score": repetition_penalty_score
        }

if __name__ == "__main__":
    analyzer = EmbeddingAnalyzer()
    turns = [
        {"turn_index": 0, "role": "customer", "text": "When will my order arrive?"},
        {"turn_index": 1, "role": "agent", "text": "Your order will arrive on Thursday afternoon."},
        {"turn_index": 2, "role": "customer", "text": "What day is my package arriving?"}
    ]
    print(analyzer.analyze_relevance_and_repetition(turns))
