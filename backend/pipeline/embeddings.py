import logging
import numpy as np
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class EmbeddingAnalyzer:
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        self.model_name = model_name
        self.model = None
        self._is_initialized = False

    def _init_model(self):
        if not self._is_initialized:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading SentenceTransformer model '{self.model_name}'...")
                self.model = SentenceTransformer(self.model_name)
            except Exception as e:
                logger.warning(f"Failed to load SentenceTransformer model ({e}). Using TF-IDF cosine similarity fallback.")
                self.model = None
            self._is_initialized = True

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.dot(vec1, vec2) / (norm1 * norm2))

    def analyze_relevance_and_repetition(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compute turn-by-turn customer->agent response relevance and customer query repetition.
        """
        self._init_model()
        
        turn_embeddings = []
        if self.model:
            texts = [t["text"] for t in turns]
            try:
                embeddings = self.model.encode(texts, show_progress_bar=False)
                turn_embeddings = [np.array(e) for e in embeddings]
            except Exception as e:
                logger.error(f"Error encoding embeddings: {e}")

        # 1. Response Relevance: Cosine similarity between Customer turn and immediate Agent turn
        relevance_scores = []
        for i in range(len(turns) - 1):
            curr_turn = turns[i]
            next_turn = turns[i+1]

            if curr_turn["role"] == "customer" and next_turn["role"] == "agent":
                if turn_embeddings and i < len(turn_embeddings) and (i+1) < len(turn_embeddings):
                    sim = self._cosine_similarity(turn_embeddings[i], turn_embeddings[i+1])
                else:
                    # Fallback text overlap Jaccard
                    set1 = set(curr_turn["text"].lower().split())
                    set2 = set(next_turn["text"].lower().split())
                    sim = len(set1.intersection(set2)) / max(1, len(set1.union(set2)))
                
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

                if turn_embeddings and idx1 < len(turn_embeddings) and idx2 < len(turn_embeddings):
                    sim = self._cosine_similarity(turn_embeddings[idx1], turn_embeddings[idx2])
                else:
                    set1 = set(t1["text"].lower().split())
                    set2 = set(t2["text"].lower().split())
                    sim = len(set1.intersection(set2)) / max(1, len(set1.union(set2)))

                if sim > 0.85:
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
