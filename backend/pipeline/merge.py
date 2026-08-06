import re
import logging
from typing import List, Dict, Any
from .diarization import llm_diarize_and_split

logger = logging.getLogger(__name__)

GREETING_PATTERNS = [
    r"thank you for calling",
    r"thanks for calling",
    r"welcome to",
    r"my name is",
    r"how (can|may) i (help|assist)",
    r"customer (support|service|care)",
    r"how are you doing today"
]

def align_stt_and_diarization(stt_data: Dict[str, Any], diarization_segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Align whisper segments/words with pyannote speaker segments using maximum timestamp overlap.
    If diarization is un-segmented or produces 1 turn, runs LLM Diarization & Turn Separation pass!
    """
    whisper_segments = stt_data.get("segments", [])
    if not diarization_segments or len(diarization_segments) <= 1:
        full_text = stt_data.get("text", "")
        # Run LLM-driven speaker turn diarization
        llm_turns = llm_diarize_and_split(full_text)
        if len(llm_turns) > 1:
            grouped = []
            for t in llm_turns:
                grouped.append({
                    "speaker_id": "SPEAKER_00" if t["role"] == "agent" else "SPEAKER_01",
                    "start": 0.0,
                    "end": 0.0,
                    "text": t["text"]
                })
            return grouped

        return [{
            "speaker_id": "SPEAKER_00",
            "start": seg["start"],
            "end": seg["end"],
            "text": seg["text"]
        } for seg in whisper_segments]

    aligned_turns = []

    for seg in whisper_segments:
        seg_start = seg["start"]
        seg_end = seg["end"]
        seg_text = seg["text"]

        best_speaker = "SPEAKER_00"
        max_overlap = -1.0

        for d_seg in diarization_segments:
            d_start = d_seg["start"]
            d_end = d_seg["end"]
            
            overlap_start = max(seg_start, d_start)
            overlap_end = min(seg_end, d_end)
            overlap = max(0.0, overlap_end - overlap_start)

            if overlap > max_overlap:
                max_overlap = overlap
                best_speaker = d_seg["speaker_id"]

        aligned_turns.append({
            "speaker_id": best_speaker,
            "start": seg_start,
            "end": seg_end,
            "text": seg_text
        })

    grouped_turns = []
    current_turn = None

    for item in aligned_turns:
        if not current_turn:
            current_turn = {
                "speaker_id": item["speaker_id"],
                "start": item["start"],
                "end": item["end"],
                "text": item["text"]
            }
        elif current_turn["speaker_id"] == item["speaker_id"]:
            current_turn["end"] = item["end"]
            current_turn["text"] += " " + item["text"]
        else:
            grouped_turns.append(current_turn)
            current_turn = {
                "speaker_id": item["speaker_id"],
                "start": item["start"],
                "end": item["end"],
                "text": item["text"]
            }
    if current_turn:
        grouped_turns.append(current_turn)

    # Check if final grouped turns collapsed into 1 turn - if so, run LLM Diarization
    if len(grouped_turns) <= 1:
        full_text = stt_data.get("text", "")
        llm_turns = llm_diarize_and_split(full_text)
        if len(llm_turns) > 1:
            grouped = []
            for t in llm_turns:
                grouped.append({
                    "speaker_id": "SPEAKER_00" if t["role"] == "agent" else "SPEAKER_01",
                    "start": 0.0,
                    "end": 0.0,
                    "text": t["text"]
                })
            return grouped

    return grouped_turns

def assign_roles(grouped_turns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Determine agent vs customer role for each speaker_id using greeting phrase heuristics.
    """
    speaker_scores = {}

    for turn in grouped_turns:
        spk = turn["speaker_id"]
        text_lower = turn["text"].lower()
        if spk not in speaker_scores:
            speaker_scores[spk] = 0

        for pat in GREETING_PATTERNS:
            if re.search(pat, text_lower):
                speaker_scores[spk] += 10
                break

        if "is there anything else" in text_lower or "have a great day" in text_lower:
            speaker_scores[spk] += 5

    agent_speaker = None
    max_score = 0
    for spk, score in speaker_scores.items():
        if score > max_score:
            max_score = score
            agent_speaker = spk

    if not agent_speaker and grouped_turns:
        agent_speaker = grouped_turns[0]["speaker_id"]

    role_tagged_turns = []
    for idx, turn in enumerate(grouped_turns):
        role = "agent" if turn["speaker_id"] == agent_speaker else "customer"
        role_tagged_turns.append({
            "turn_index": idx + 1,
            "speaker_id": turn["speaker_id"],
            "role": role,
            "text": turn["text"].strip(),
            "start": turn.get("start"),
            "end": turn.get("end")
        })

    return role_tagged_turns

def parse_text_transcript(transcript_text: str) -> List[Dict[str, Any]]:
    """
    Parse raw transcript text (with 'Agent:', 'Customer:', 'Speaker 1:', etc. or plain lines).
    Runs LLM Diarization if raw text has no role prefixes.
    """
    lines = [line.strip() for line in transcript_text.strip().split("\n") if line.strip()]
    has_role_prefixes = any(re.match(r"^(Agent|Customer|Rep|Representative|User|Client|Speaker\s*\d+|SPEAKER_\d+):", line, re.IGNORECASE) for line in lines)

    if not has_role_prefixes and len(lines) == 1:
        # Single continuous block of text - run LLM Diarization
        llm_turns = llm_diarize_and_split(transcript_text)
        if len(llm_turns) > 1:
            return llm_turns

    raw_turns = []
    current_role = None
    current_speaker_id = None
    current_text_parts = []

    for line in lines:
        match_role = re.match(r"^(Agent|Customer|Rep|Representative|User|Client|Speaker\s*\d+|SPEAKER_\d+):\s*(.*)$", line, re.IGNORECASE)
        if match_role:
            label = match_role.group(1).lower()
            content = match_role.group(2).strip()

            if "agent" in label or "rep" in label or "representative" in label or label == "speaker 1":
                role = "agent"
                speaker_id = "SPEAKER_00"
            elif "customer" in label or "user" in label or "client" in label or label == "speaker 2":
                role = "customer"
                speaker_id = "SPEAKER_01"
            else:
                role = "agent" if "1" in label else "customer"
                speaker_id = f"SPEAKER_{label.upper()}"

            if current_role and current_text_parts:
                raw_turns.append({
                    "speaker_id": current_speaker_id,
                    "role": current_role,
                    "text": " ".join(current_text_parts)
                })
                current_text_parts = []

            current_role = role
            current_speaker_id = speaker_id
            current_text_parts.append(content)
        else:
            if current_role:
                current_text_parts.append(line)
            else:
                current_text_parts.append(line)

    if current_role and current_text_parts:
        raw_turns.append({
            "speaker_id": current_speaker_id,
            "role": current_role,
            "text": " ".join(current_text_parts)
        })

    if not raw_turns and lines:
        grouped = []
        for idx, line in enumerate(lines):
            speaker_id = f"SPEAKER_0{idx % 2}"
            grouped.append({
                "speaker_id": speaker_id,
                "text": line
            })
        raw_turns = assign_roles(grouped)
    else:
        for idx, turn in enumerate(raw_turns):
            turn["turn_index"] = idx + 1

    return raw_turns
