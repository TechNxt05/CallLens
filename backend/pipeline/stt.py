import os
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class WhisperTranscriber:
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
        Transcribe audio file and return word-level & segment-level details.
        """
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
