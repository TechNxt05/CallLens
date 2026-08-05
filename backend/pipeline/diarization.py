import os
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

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
            
            # Detect non-silent chunks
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
