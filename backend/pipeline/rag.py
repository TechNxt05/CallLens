import os
import json
import logging
import re
import numpy as np
from typing import List, Dict, Any, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ..db import get_evaluations
from .llm_judge import LLMJudge

logger = logging.getLogger(__name__)

RAG_SYSTEM_PROMPT = """You are CallLens AI, an expert Customer Service QA & Call Intelligence Assistant.
You have access to retrieved customer service call evaluations and transcripts.

Answer the user's query thoroughly using ONLY the provided retrieved call context.
Always cite specific call IDs using the format [Call #conversation_id] when referencing facts, sentiment, issues, or agent performance.
When asked about Agent Performance or Agent Quality Scores, clearly state the Agent's Average Quality Score, Total Calls Handled, and Resolution Rate across retrieved calls.

If the context does not contain enough information to answer, state that clearly while summarizing what relevant call data was found.
"""

class RAGEngine:
    """
    Lightweight RAG Engine powered by Customer & Agent Intent Vector Retrieval + LLM Synthesis.
    Optimized for zero PyTorch overhead on low-memory servers (Render Free Tier 512MB RAM).
    """
    def __init__(self, model_name: str = "tfidf-vector-search"):
        self.model_name = model_name
        self.judge = LLMJudge()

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
Customer Name: {c_name} | Customer ID: {c_id} | Agent Name: {a_name} | Order ID: {order_id}
Quality Score: {score}/100 | Resolution Status: {status}
Topics: {', '.join(topics)}
Flagged Inconsistencies: {json.dumps(issues)}
Verdict / Analysis: {verdict}
Transcript Snippet:{transcript_text[:1200]}
"""
        return doc

    def query(
        self,
        user_query: str,
        top_k: int = 6,
        customer_id_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        all_calls = get_evaluations(limit=100, customer_id=customer_id_filter)

        if not all_calls:
            return {
                "answer": "No call records found in the database to answer your query.",
                "retrieved_calls": []
            }

        query_lower = user_query.lower()

        # 1. Customer & Agent Intent Extraction
        requested_customer_name = None
        requested_customer_id = None
        requested_agent_name = None

        # Check for agent mentions like "Alex", "Agent Alex", "quality score of Alex"
        for c in all_calls:
            aname = str(c.get("agent_name", "")).strip()
            # Extract first name e.g. "Alex" from "Alex (Agent)"
            first_name = aname.split()[0].lower() if aname else ""
            if (aname and aname.lower() in query_lower) or (first_name and len(first_name) > 2 and first_name in query_lower):
                requested_agent_name = aname
                break

        # Check for customer mentions
        for c in all_calls:
            name = str(c.get("customer_name", "")).strip()
            cid = str(c.get("customer_id", "")).strip()
            if name and len(name) > 1 and name.lower() in query_lower:
                requested_customer_name = name
                requested_customer_id = cid
                break
            if cid and len(cid) > 1 and cid.lower() in query_lower:
                requested_customer_id = cid
                requested_customer_name = name
                break

        if not requested_customer_name:
            if "customer a" in query_lower or "msd" in query_lower:
                for c in all_calls:
                    if "msd" in str(c.get("customer_name", "")).lower() or "customer a" in str(c.get("customer_name", "")).lower():
                        requested_customer_name = c.get("customer_name")
                        requested_customer_id = c.get("customer_id")
                        break

        # Filter database records based on intent
        matched_calls = []
        if requested_customer_name or requested_customer_id:
            for c in all_calls:
                c_name = str(c.get("customer_name", "")).lower()
                c_id = str(c.get("customer_id", "")).lower()
                if (requested_customer_name and requested_customer_name.lower() in c_name) or (requested_customer_id and requested_customer_id.lower() in c_id):
                    matched_calls.append(c)

        if requested_agent_name:
            agent_calls = [c for c in all_calls if requested_agent_name.lower() in str(c.get("agent_name", "")).lower()]
            if agent_calls:
                matched_calls = agent_calls

        target_calls = matched_calls if matched_calls else all_calls

        # Pre-compute Agent Aggregate Stats if query asks about agent performance or scores
        agent_stats_summary = ""
        if requested_agent_name or "score" in query_lower or "performance" in query_lower or "agent" in query_lower:
            agent_names = list(set([c.get("agent_name", "Agent") for c in target_calls]))
            stat_lines = []
            for a in agent_names:
                a_calls = [c for c in target_calls if c.get("agent_name") == a]
                if a_calls:
                    avg_sc = round(sum(c.get("overall_score", 0) for c in a_calls) / len(a_calls), 1)
                    resolved_cnt = sum(1 for c in a_calls if "fully" in str(c.get("resolution_status", "")).lower())
                    res_rate = round((resolved_cnt / len(a_calls)) * 100, 1)
                    stat_lines.append(f"- Agent '{a}': Handled {len(a_calls)} calls | Average Quality Score: {avg_sc}/100 | Resolution Rate: {res_rate}%")
            agent_stats_summary = "Pre-Computed Agent Performance Stats:\n" + "\n".join(stat_lines) + "\n\n"

        call_docs = [self._format_call_doc(c) for c in target_calls]

        # TF-IDF Vector Search
        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
            corpus = [user_query] + call_docs
            tfidf_matrix = vectorizer.fit_transform(corpus)

            query_vec = tfidf_matrix[0:1]
            docs_matrix = tfidf_matrix[1:]

            sims = cosine_similarity(query_vec, docs_matrix)[0]
            top_indices = np.argsort(sims)[::-1][:top_k]
            retrieved_indices = list(top_indices)
        except Exception as e:
            logger.warning(f"TF-IDF vector search fallback: {e}")
            retrieved_indices = list(range(min(top_k, len(target_calls))))

        retrieved_calls = [target_calls[i] for i in retrieved_indices]
        retrieved_texts = [call_docs[i] for i in retrieved_indices]

        context_str = "\n======================\n".join(retrieved_texts)

        prompt = f"""{agent_stats_summary}Retrieved Call Database Context:
======================
{context_str}
======================

User Query: {user_query}

Answer the query based strictly on the retrieved call context and pre-computed agent performance stats above:"""

        # Generate RAG response using LLM Provider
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
                model = genai.GenerativeModel("gemini-1.5-flash")
                resp = model.generate_content(f"{RAG_SYSTEM_PROMPT}\n\n{prompt}")
                answer = resp.text
            except Exception as e:
                logger.warning(f"Gemini RAG call failed ({e}).")

        if not answer:
            summary_lines = []
            if agent_stats_summary:
                summary_lines.append(agent_stats_summary)
            for c in retrieved_calls:
                summary_lines.append(f"- [Call #{c.get('conversation_id')}] Agent: {c.get('agent_name')} | Customer: {c.get('customer_name')} ({c.get('customer_id')}) | Score: {c.get('overall_score')}/100 | Status: {c.get('resolution_status')}")
            answer = f"Found {len(retrieved_calls)} relevant calls for your query:\n" + "\n".join(summary_lines)

        return {
            "answer": answer,
            "retrieved_calls": [
                {
                    "conversation_id": c.get("conversation_id"),
                    "customer_id": c.get("customer_id"),
                    "customer_name": c.get("customer_name"),
                    "agent_name": c.get("agent_name"),
                    "overall_score": c.get("overall_score"),
                    "resolution_status": c.get("resolution_status"),
                    "final_verdict": c.get("final_verdict")
                }
                for c in retrieved_calls
            ]
        }
