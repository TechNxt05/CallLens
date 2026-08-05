import os
import json
import logging
import requests
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from .rubric import RubricConfig, DEFAULT_RUBRIC, RubricMetric

logger = logging.getLogger(__name__)

def score_to_bin(score: float) -> str:
    if score < 60:
        return "low"
    elif score < 80:
        return "medium"
    else:
        return "high"

def compute_inter_judge_agreement(
    groq_scores: Dict[str, int],
    gemini_scores: Dict[str, int]
) -> Dict[str, Any]:
    """
    Compute inter-judge score agreement metrics between Groq and Gemini.
    """
    all_metrics = list(set(groq_scores.keys()).intersection(set(gemini_scores.keys())))
    if not all_metrics:
        return {
            "overall_agreement_score": 1.0,
            "per_metric_diff": {},
            "flagged_disagreements": [],
            "groq_scores": groq_scores,
            "gemini_scores": gemini_scores
        }

    diffs = {}
    bin_matches = 0
    flagged_disagreements = []

    for m in all_metrics:
        g_score = groq_scores[m]
        gm_score = gemini_scores[m]
        diff = abs(g_score - gm_score)
        diffs[m] = diff

        if diff > 20:
            flagged_disagreements.append(m)

        if score_to_bin(g_score) == score_to_bin(gm_score):
            bin_matches += 1

    overall_agreement = round(bin_matches / len(all_metrics), 3)

    return {
        "overall_agreement_score": overall_agreement,
        "per_metric_diff": diffs,
        "flagged_disagreements": flagged_disagreements,
        "groq_scores": groq_scores,
        "gemini_scores": gemini_scores
    }

class LLMJudge:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

    def _build_prompt_schema(self, rubric: RubricConfig) -> Tuple[str, List[str]]:
        metric_instructions = []
        metric_keys = []
        for m in rubric.metrics:
            metric_keys.append(m.id)
            metric_instructions.append(f"- {m.name} ('{m.id}', weight {m.weight}%): {m.prompt_instruction}")

        prompt = f"""You are an expert Customer Service QA Judge. Evaluate the conversation transcript based on the following rubric criteria:

{chr(10).join(metric_instructions)}

Produce a structured JSON object with this exact schema:
{{
  "metric_scores": {{
{",".join([f'    "{k}": <int 0-100>' for k in metric_keys])}
  }},
  "resolution_status": "<Fully Resolved | Partially Resolved | Unresolved | Escalated>",
  "resolution_confidence": <float 0.0-1.0>,
  "communication_details": {{
    "clarity": <int 0-100>,
    "professionalism": <int 0-100>,
    "politeness": <int 0-100>,
    "empathy": <int 0-100>
  }},
  "flow_coherence_score": <int 0-100>,
  "strengths": [<string>, ...],
  "weaknesses": [<string>, ...],
  "recommended_improvements": [<string>, ...],
  "final_verdict": "<summary evaluation paragraph>"
}}
"""
        return prompt, metric_keys

    def evaluate_conversation(
        self,
        transcript_turns: List[Dict[str, Any]],
        nlp_context: Dict[str, Any],
        eval_mode: str = "single",
        rubric: Optional[RubricConfig] = None
    ) -> Dict[str, Any]:
        rubric = rubric or DEFAULT_RUBRIC
        system_prompt, metric_keys = self._build_prompt_schema(rubric)

        formatted_transcript = "\n".join([
            f"[Turn {t['turn_index']}] {t['role'].upper()}: {t['text']}"
            for t in transcript_turns
        ])

        user_prompt = f"""
Transcript:
{formatted_transcript}

Pre-computed NLP Context:
- Sentiment Delta: {nlp_context.get('sentiment', {}).get('delta', 0)}
- Flagged Repetitions: {len(nlp_context.get('embeddings', {}).get('flagged_repetitions', []))}
- Flagged Contradictions: {len(nlp_context.get('consistency', {}).get('flagged_contradictions', []))}
- Top Customer Topics: {nlp_context.get('topics', {}).get('customer_topics', [])}

Evaluate this conversation and return ONLY valid JSON matching the specified schema.
"""

        if eval_mode == "dual_judge":
            if not self.gemini_api_key:
                raise ValueError("GEMINI_API_KEY env var is required for 'dual_judge' mode. Please configure GEMINI_API_KEY in .env file.")

            groq_res = self._call_groq(system_prompt, user_prompt) or self._rule_based_fallback(transcript_turns, nlp_context, rubric)
            gemini_res = self._call_gemini(system_prompt, user_prompt) or self._rule_based_fallback(transcript_turns, nlp_context, rubric)

            groq_scores = groq_res.get("metric_scores", {})
            gemini_scores = gemini_res.get("metric_scores", {})

            agreement = compute_inter_judge_agreement(groq_scores, gemini_scores)

            groq_res["judge_agreement"] = agreement
            return groq_res

        # Single Judge Mode (Groq primary -> Gemini fallback -> Ollama fallback -> Rule-based fallback)
        if self.groq_api_key:
            try:
                res = self._call_groq(system_prompt, user_prompt)
                if res:
                    return res
            except Exception as e:
                logger.warning(f"Groq API call failed: {e}")

        if self.gemini_api_key:
            try:
                res = self._call_gemini(system_prompt, user_prompt)
                if res:
                    return res
            except Exception as e:
                logger.warning(f"Gemini API call failed: {e}")

        try:
            res = self._call_ollama(system_prompt, user_prompt)
            if res:
                return res
        except Exception as e:
            logger.warning(f"Ollama call failed: {e}")

        return self._rule_based_fallback(transcript_turns, nlp_context, rubric)

    def _call_groq(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        from groq import Groq
        client = Groq(api_key=self.groq_api_key)
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
            max_tokens=1200
        )
        content = completion.choices[0].message.content
        return json.loads(content)

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        import google.generativeai as genai
        genai.configure(api_key=self.gemini_api_key)
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            generation_config={"response_mime_type": "application/json"}
        )
        resp = model.generate_content(f"{system_prompt}\n\n{user_prompt}")
        return json.loads(resp.text)

    def _call_ollama(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        url = f"{self.ollama_host}/api/generate"
        payload = {
            "model": self.ollama_model,
            "prompt": f"{system_prompt}\n\n{user_prompt}",
            "format": "json",
            "stream": False
        }
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code == 200:
            return json.loads(resp.json().get("response", "{}"))
        return None

    def _rule_based_fallback(self, transcript_turns: List[Dict[str, Any]], nlp_context: Dict[str, Any], rubric: RubricConfig) -> Dict[str, Any]:
        sentiment_delta = nlp_context.get("sentiment", {}).get("delta", 0.0)
        reps = len(nlp_context.get("embeddings", {}).get("flagged_repetitions", []))
        contras = len(nlp_context.get("consistency", {}).get("flagged_contradictions", []))

        status = "Fully Resolved" if (contras == 0 and reps == 0) else "Partially Resolved"

        scores = {}
        for m in rubric.metrics:
            if m.id in ["intent_recognition", "concern_coverage"]:
                scores[m.id] = 90 if reps == 0 else 75
            elif m.id in ["resolution_quality", "correctness_consistency"]:
                scores[m.id] = 90 if contras == 0 else 65
            elif m.id in ["repetition_penalty"]:
                scores[m.id] = max(0, 100 - (reps * 15))
            else:
                scores[m.id] = 85 if sentiment_delta >= 0 else 70

        return {
            "metric_scores": scores,
            "resolution_status": status,
            "resolution_confidence": 0.90,
            "communication_details": {"clarity": 88, "professionalism": 90, "politeness": 90, "empathy": 85},
            "flow_coherence_score": 85,
            "strengths": ["Agent maintained professional tone"],
            "weaknesses": ["Minor delays during query resolution"] if reps > 0 else [],
            "recommended_improvements": ["Acknowledge order details earlier"],
            "final_verdict": f"The call was completed with resolution status '{status}'."
        }
