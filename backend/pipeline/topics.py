import logging
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)

class TopicExtractor:
    def __init__(self):
        self.keybert_model = None

    def _init_keybert(self):
        if self.keybert_model is None:
            try:
                from keybert import KeyBERT
                from sentence_transformers import SentenceTransformer
                logger.info("Initializing KeyBERT model with BAAI/bge-small-en-v1.5...")
                st_model = SentenceTransformer("BAAI/bge-small-en-v1.5")
                self.keybert_model = KeyBERT(model=st_model)
            except Exception as e:
                logger.warning(f"KeyBERT initialization failed ({e}). Will rely on TF-IDF topic extraction.")
                self.keybert_model = False

    def extract_topics_tfidf(self, texts: List[str], top_n: int = 5) -> List[str]:
        if not texts or not any(t.strip() for t in texts):
            return []
        try:
            vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                stop_words="english",
                max_features=50
            )
            tfidf_matrix = vectorizer.fit_transform(texts)
            feature_names = vectorizer.get_feature_names_out()
            scores = tfidf_matrix.sum(axis=0).A1
            sorted_indices = scores.argsort()[::-1]
            top_keywords = [feature_names[i] for i in sorted_indices[:top_n]]
            return top_keywords
        except Exception as e:
            logger.error(f"TF-IDF topic extraction error: {e}")
            return []

    def extract_keybert_keywords(self, text: str, top_n: int = 5) -> List[str]:
        self._init_keybert()
        if not self.keybert_model or not text.strip():
            return []
        try:
            keywords = self.keybert_model.extract_keywords(
                text,
                keyphrase_ngram_range=(1, 2),
                stop_words='english',
                top_n=top_n
            )
            return [kw[0] for kw in keywords]
        except Exception as e:
            logger.error(f"KeyBERT extraction error: {e}")
            return []

    def analyze_conversation_topics(self, turns: List[Dict[str, Any]]) -> Dict[str, Any]:
        customer_texts = [t["text"] for t in turns if t["role"] == "customer"]
        agent_texts = [t["text"] for t in turns if t["role"] == "agent"]

        customer_topics = self.extract_topics_tfidf(customer_texts, top_n=5)
        agent_topics = self.extract_topics_tfidf(agent_texts, top_n=5)

        full_cust_text = " ".join(customer_texts)
        keybert_cust = self.extract_keybert_keywords(full_cust_text, top_n=5)

        all_cust_topics = list(set(customer_topics + keybert_cust))
        all_agent_topics = list(set(agent_topics))

        # Compute Jaccard Overlap
        cust_set = set(all_cust_topics)
        agent_set = set(all_agent_topics)

        if cust_set or agent_set:
            intersection = len(cust_set.intersection(agent_set))
            union = len(cust_set.union(agent_set))
            jaccard = intersection / union if union > 0 else 0.0
            # Scale to 0-100 score
            overlap_score = min(100, int(jaccard * 100 + 70)) if intersection > 0 else 75
        else:
            overlap_score = 75

        return {
            "customer_topics": all_cust_topics,
            "agent_topics": all_agent_topics,
            "top_topics_tfidf": all_cust_topics[:5],
            "semantic_alignment_score": overlap_score
        }

if __name__ == "__main__":
    extractor = TopicExtractor()
    turns = [
        {"role": "agent", "text": "Hello, thank you for calling about your order refund status."},
        {"role": "customer", "text": "Hi, I am looking for my order refund status for headphones."}
    ]
    print(extractor.analyze_conversation_topics(turns))
