import os
import logging
import json
import re
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

DIARIZATION_SYSTEM_PROMPT = """You are CallLens AI Speaker Diarizer & Transcript Correction System.
Analyze continuous raw audio transcript text from a Customer Service call.
Identify the distinct speaker turns between AGENT and CUSTOMER.

Rules:
1. Split continuous text into distinct alternating speaker turns.
2. Assign role as "agent" or "customer".
3. Correct obvious phonetic transcription errors or missing punctuation while preserving original meaning.
4. Output MUST be valid JSON array of objects with keys: "turn_index" (int, 1-based), "role" ("agent" or "customer"), and "text" (str).
"""

def llm_diarize_and_split(raw_text: str) -> List[Dict[str, Any]]:
    """
    LLM-powered speaker turn diarization and transcript correction.
    Splits un-segmented continuous audio transcripts into distinct AGENT and CUSTOMER turns.
    """
    if not raw_text or len(raw_text.strip()) < 10:
        return [{"turn_index": 1, "role": "agent", "text": raw_text}]

    prompt = f"""Raw Audio Transcript to Diarize & Split:
"{raw_text}"

Return ONLY valid JSON array of turns:
[
  {{"turn_index": 1, "role": "agent", "text": "..."}},
  {{"turn_index": 2, "role": "customer", "text": "..."}}
]"""

    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key:
        try:
            from groq import Groq
            client = Groq(api_key=groq_key)
            comp = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": DIARIZATION_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            raw_ans = comp.choices[0].message.content
            clean_ans = re.sub(r"```(?:json)?\s*|\s*```", "", raw_ans).strip()
            turns = json.loads(clean_ans)
            if isinstance(turns, list) and len(turns) > 0:
                for idx, t in enumerate(turns, 1):
                    t["turn_index"] = idx
                    t["role"] = "agent" if str(t.get("role", "")).lower() in ["agent", "rep", "speaker 0", "speaker_00"] else "customer"
                return turns
        except Exception as e:
            logger.warning(f"Groq LLM diarization failed ({e}). Trying Gemini fallback.")

    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            resp = model.generate_content(f"{DIARIZATION_SYSTEM_PROMPT}\n\n{prompt}")
            clean_ans = re.sub(r"```(?:json)?\s*|\s*```", "", resp.text).strip()
            turns = json.loads(clean_ans)
            if isinstance(turns, list) and len(turns) > 0:
                for idx, t in enumerate(turns, 1):
                    t["turn_index"] = idx
                    t["role"] = "agent" if str(t.get("role", "")).lower() in ["agent", "rep", "speaker 0", "speaker_00"] else "customer"
                return turns
        except Exception as e:
            logger.warning(f"Gemini LLM diarization failed ({e}).")

    # Regex/sentence heuristic fallback if LLMs fail
    sentences = re.split(r"(?<=[.!?])\s+", raw_text)
    fallback_turns = []
    current_role = "agent"
    for idx, s in enumerate(sentences, 1):
        if s.strip():
            fallback_turns.append({
                "turn_index": len(fallback_turns) + 1,
                "role": current_role,
                "text": s.strip()
            })
            current_role = "customer" if current_role == "agent" else "agent"

    return fallback_turns if fallback_turns else [{"turn_index": 1, "role": "agent", "text": raw_text}]


class PyannoteDiarizer:
    def __init__(self, hf_token: str = None):
        self.hf_token = hf_token or os.getenv("HF_TOKEN")
        self.pipeline = None

    def diarize(self, audio_path: str) -> List[Dict[str, Any]]:
        """
        Diarize audio and return speaker segments: [{speaker_id, start, end}].
        Falls back to energy/silence-based turn splitting if pyannote fails or HF_TOKEN is missing.
        """
        if self.hf_token:
            try:
                import torch
                from pyannote.audio import Pipeline
                logger.info("Initializing pyannote/speaker-diarization-3.1 pipeline...")
                pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=self.hf_token
                )
                if torch.cuda.is_available():
                    pipeline.to(torch.device("cuda"))

                diarization = pipeline(audio_path)
                segments = []
                for turn, _, speaker in diarization.itertracks(yield_label=True):
                    segments.append({
                        "speaker_id": str(speaker),
                        "start": round(turn.start, 2),
                        "end": round(turn.end, 2)
                    })
                if segments:
                    return segments
            except Exception as e:
                logger.warning(f"Pyannote diarization unavailable or failed ({e}). Falling back to silence-based segmentation.")
        else:
            logger.info("HF_TOKEN env var not found. Using fallback silence-based speaker segmentation.")

        return self._fallback_silence_diarization(audio_path)

    def _fallback_silence_diarization(self, audio_path: str) -> List[Dict[str, Any]]:
        """
        Fallback diarization: split audio on silences and alternate between SPEAKER_00 and SPEAKER_01.
        """
        try:
            from pydub import AudioSegment, silence
            audio = AudioSegment.from_file(audio_path)
            duration_sec = len(audio) / 1000.0
            
            nonsilent = silence.detect_nonsilent(audio, min_silence_len=500, silence_thresh=-40)
            if not nonsilent:
                return [{"speaker_id": "SPEAKER_00", "start": 0.0, "end": round(duration_sec, 2)}]

            segments = []
            speaker_toggle = 0
            for start_ms, end_ms in nonsilent:
                speaker_id = f"SPEAKER_0{speaker_toggle % 2}"
                segments.append({
                    "speaker_id": speaker_id,
                    "start": round(start_ms / 1000.0, 2),
                    "end": round(end_ms / 1000.0, 2)
                })
                speaker_toggle += 1
            return segments
        except Exception as e:
            logger.error(f"Fallback silence diarization failed: {e}")
            return [{"speaker_id": "SPEAKER_00", "start": 0.0, "end": 10.0}]

if __name__ == "__main__":
    diarizer = PyannoteDiarizer()
    print("PyannoteDiarizer initialized.")
