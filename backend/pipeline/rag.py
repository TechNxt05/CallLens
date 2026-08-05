import os
import json
import logging
import numpy as np
from typing import List, Dict, Any, Optional
from ..db import get_evaluations
from .llm_judge import LLMJudge

logger = logging.getLogger(__name__)

RAG_SYSTEM_PROMPT = """You are CallLens AI, an expert Customer Service QA & Call Intelligence Assistant.
You have access to retrieved customer service call evaluations and transcripts.

Answer the user's query thoroughly using ONLY the provided retrieved call context.
Always cite specific call IDs using the format [Call #conversation_id] when referencing facts, sentiment, issues, or agent performance.

If the context does not contain enough information to answer, state that clearly while summarizing what relevant call data was found.
"""

class RAGEngine:
    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5"):
        self.model_name = model_name
        self.st_model = None
        self.judge = LLMJudge()

    def _init_model(self):
        if self.st_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading RAG SentenceTransformer model '{self.model_name}'...")
                self.st_model = SentenceTransformer(self.model_name)
            except Exception as e:
                logger.warning(f"RAG embedding model failed ({e}). Fallback keyword search will be used.")
                self.st_model = None

    def _format_call_doc(self, call: Dict[str, Any]) -> str:
        conv_id = call.get("conversation_id", "Unknown")
        c_id = call.get("customer_id", "N/A")
        c_name = call.get("customer_name", "Customer")
        a_name = call.get("agent_name", "Agent")
        order_id = call.get("order_id", "N/A")
        score = call.get("overall_score", 0)
        status = call.get("resolution_status", "N/A")
        verdict = call.get("final_verdict", "")
        topics = call.get("top_topics_tfidf", [])
        issues = call.get("flagged_issues", [])

        transcript_text = ""
        for t in call.get("transcript", []):
            transcript_text += f"\n  - {t.get('role', 'speaker').upper()}: {t.get('text', '')}"

        doc = f"""[Call #{conv_id}]
Customer: {c_name} (ID: {c_id}) | Agent: {a_name} | Order ID: {order_id}
Quality Score: {score}/100 | Resolution Status: {status}
Topics: {', '.join(topics)}
Flagged Issues: {json.dumps(issues)}
Verdict / Analysis: {verdict}
Transcript Snippet:{transcript_text[:1200]}
"""
        return doc

    def query(
        self,
        user_query: str,
        top_k: int = 4,
        customer_id_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        self._init_model()
        all_calls = get_evaluations(limit=100, customer_id=customer_id_filter)

        if not all_calls:
            return {
                "answer": "No call records found in the database to answer your query.",
                "retrieved_calls": []
            }

        call_docs = [self._format_call_doc(c) for c in all_calls]

        # Semantic Vector Search
        retrieved_indices = []
        if self.st_model:
            try:
                query_emb = self.st_model.encode([user_query])[0]
                doc_embs = self.st_model.encode(call_docs, show_progress_bar=False)

                sims = [
                    float(np.dot(query_emb, d_emb) / (np.linalg.norm(query_emb) * np.linalg.norm(d_emb)))
                    for d_emb in doc_embs
                ]
                top_indices = np.argsort(sims)[::-1][:top_k]
                retrieved_indices = list(top_indices)
            except Exception as e:
                logger.error(f"RAG vector embedding search failed: {e}")

        if not retrieved_indices:
            # Fallback keyword overlap search
            q_words = set(user_query.lower().split())
            scores = []
            for doc in call_docs:
                d_words = set(doc.lower().split())
                scores.append(len(q_words.intersection(d_words)))
            top_indices = np.argsort(scores)[::-1][:top_k]
            retrieved_indices = list(top_indices)

        retrieved_calls = [all_calls[i] for i in retrieved_indices]
        retrieved_texts = [call_docs[i] for i in retrieved_indices]

        context_str = "\n======================\n".join(retrieved_texts)

        prompt = f"""Retrieved Call Database Context:
======================
{context_str}
======================

User Query: {user_query}

Answer the query based strictly on the retrieved call context above:"""

        # Generate RAG response using LLM Provider (Groq -> Gemini -> Ollama -> Rule-based synthesis)
        answer = ""
        if self.judge.groq_api_key:
            try:
                from groq import Groq
                client = Groq(api_key=self.judge.groq_api_key)
                comp = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": RAG_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    max_tokens=800
                )
                answer = comp.choices[0].message.content
            except Exception as e:
                logger.warning(f"Groq RAG call failed ({e}). Trying fallback.")

        if not answer and self.judge.gemini_api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.judge.gemini_api_key)
                model = genai.GenerativeModel("gemini-2.0-flash")
                resp = model.generate_content(f"{RAG_SYSTEM_PROMPT}\n\n{prompt}")
                answer = resp.text
            except Exception as e:
                logger.warning(f"Gemini RAG call failed ({e}).")

        if not answer:
            # Rule-based RAG synthesis fallback
            summary_lines = []
            for c in retrieved_calls:
                summary_lines.append(f"- [Call #{c.get('conversation_id')}] Customer: {c.get('customer_name')} ({c.get('customer_id')}) | Score: {c.get('overall_score')}/100 | Status: {c.get('resolution_status')} | Verdict: {c.get('final_verdict')}")
            answer = f"Found {len(retrieved_calls)} relevant calls for your query:\n" + "\n".join(summary_lines)

        return {
            "answer": answer,
            "retrieved_calls": [
                {
                    "conversation_id": c.get("conversation_id"),
                    "customer_id": c.get("customer_id"),
                    "customer_name": c.get("customer_name"),
                    "overall_score": c.get("overall_score"),
                    "resolution_status": c.get("resolution_status"),
                    "final_verdict": c.get("final_verdict")
                }
                for c in retrieved_calls
            ]
        }
