import os
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class WhisperTranscriber:
    """
    Cloud-Accelerated & Local Hybrid Whisper Transcriber.
    Uses Groq Cloud Whisper API (whisper-large-v3-turbo) for ultra-fast, zero-RAM cloud transcription
    with automatic fallback to faster-whisper local CPU.
    """
    def __init__(self, model_size: str = None, device: str = None, compute_type: str = None):
        self.model_size = model_size or os.getenv("DEFAULT_WHISPER_MODEL", "small")
        self.device = device or os.getenv("WHISPER_DEVICE", "cpu")
        self.compute_type = compute_type or os.getenv("WHISPER_COMPUTE_TYPE", "int8")
        self.model = None

    def _load_model(self):
        if self.model is None:
            try:
                from faster_whisper import WhisperModel
                logger.info(f"Loading faster-whisper model '{self.model_size}' on {self.device} ({self.compute_type})...")
                self.model = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type
                )
            except Exception as e:
                logger.error(f"Error loading faster-whisper model: {e}")
                raise e

    def transcribe(self, audio_path: str) -> Dict[str, Any]:
        """
        Transcribe audio file using Groq Cloud API or faster-whisper fallback.
        """
        groq_key = os.getenv("GROQ_API_KEY")
        if groq_key:
            try:
                from groq import Groq
                logger.info(f"Transcribing audio file '{audio_path}' via Groq Cloud Whisper API...")
                client = Groq(api_key=groq_key)
                with open(audio_path, "rb") as file:
                    transcription = client.audio.transcriptions.create(
                        file=(os.path.basename(audio_path), file.read()),
                        model="whisper-large-v3-turbo",
                        response_format="verbose_json",
                    )

                text = getattr(transcription, "text", "")
                segments = []
                raw_segments = getattr(transcription, "segments", []) or []
                for idx, seg in enumerate(raw_segments):
                    if isinstance(seg, dict):
                        s_text = seg.get("text", "").strip()
                        s_start = seg.get("start", 0.0)
                        s_end = seg.get("end", 0.0)
                    else:
                        s_text = getattr(seg, "text", "").strip()
                        s_start = getattr(seg, "start", 0.0)
                        s_end = getattr(seg, "end", 0.0)

                    segments.append({
                        "id": idx,
                        "start": round(float(s_start), 2),
                        "end": round(float(s_end), 2),
                        "text": s_text,
                        "words": []
                    })

                duration = getattr(transcription, "duration", 0.0) or (segments[-1]["end"] if segments else 10.0)

                return {
                    "text": text.strip(),
                    "language": "en",
                    "duration": round(float(duration), 2),
                    "segments": segments
                }
            except Exception as e:
                logger.warning(f"Groq Cloud Audio Whisper transcription failed ({e}). Falling back to local model.")

        # Local faster-whisper fallback
        self._load_model()
        segments_raw, info = self.model.transcribe(
            audio_path,
            beam_size=5,
            word_timestamps=True,
            language="en"
        )

        segments = []
        full_text_parts = []

        for seg in segments_raw:
            full_text_parts.append(seg.text.strip())
            words = []
            if seg.words:
                for w in seg.words:
                    words.append({
                        "word": w.word.strip(),
                        "start": round(w.start, 2),
                        "end": round(w.end, 2),
                        "probability": round(w.probability, 4)
                    })
            segments.append({
                "id": seg.id,
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "text": seg.text.strip(),
                "words": words
            })

        return {
            "text": " ".join(full_text_parts),
            "language": info.language,
            "duration": round(info.duration, 2),
            "segments": segments
        }

if __name__ == "__main__":
    print("WhisperTranscriber initialized successfully.")
