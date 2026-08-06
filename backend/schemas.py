from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

class RoleEnum(str, Enum):
    AGENT = "agent"
    CUSTOMER = "customer"

class ResolutionStatusEnum(str, Enum):
    FULLY_RESOLVED = "Fully Resolved"
    PARTIALLY_RESOLVED = "Partially Resolved"
    UNRESOLVED = "Unresolved"
    ESCALATED = "Escalated"

class TranscriptTurn(BaseModel):
    turn_index: int
    speaker_id: str = "SPEAKER_00"
    role: RoleEnum
    text: str
    start: Optional[float] = None
    end: Optional[float] = None

class IngestRequestText(BaseModel):
    transcript_text: str
    conversation_id: Optional[str] = None
    customer_id: Optional[str] = None
    customer_name: Optional[str] = None
    agent_name: Optional[str] = None
    order_id: Optional[str] = None

class IngestResponse(BaseModel):
    conversation_id: str
    turns: List[TranscriptTurn]
    total_turns: int
    agent_turn_count: int
    customer_turn_count: int
    audio_duration: Optional[float] = None

class FlaggedIssue(BaseModel):
    type: str  # repetition, contradiction, low_relevance, negative_sentiment
    turn: int
    text: str
    description: Optional[str] = None

class RedactionLogEntry(BaseModel):
    entity_type: str
    masked_pattern: str
    turn_index: Optional[int] = None

class MetricScores(BaseModel):
    intent_recognition: int = Field(..., ge=0, le=100)
    concern_coverage: int = Field(..., ge=0, le=100)
    resolution_quality: int = Field(..., ge=0, le=100)
    communication_quality: int = Field(..., ge=0, le=100)
    response_relevance: int = Field(..., ge=0, le=100)
    flow_coherence: int = Field(..., ge=0, le=100)
    sentiment_trajectory: int = Field(..., ge=0, le=100)
    repetition_penalty: int = Field(..., ge=0, le=100)
    correctness_consistency: int = Field(..., ge=0, le=100)
    semantic_alignment: int = Field(..., ge=0, le=100)

class CommunicationDetails(BaseModel):
    clarity: int = Field(100, ge=0, le=100)
    professionalism: int = Field(100, ge=0, le=100)
    politeness: int = Field(100, ge=0, le=100)
    empathy: int = Field(100, ge=0, le=100)

class EvaluationReport(BaseModel):
    conversation_id: str
    customer_id: Optional[str] = "CUST_UNKNOWN"
    customer_name: Optional[str] = "Valued Customer"
    customer_phone: Optional[str] = None
    agent_name: Optional[str] = "Agent"
    order_id: Optional[str] = None
    overall_score: int = Field(..., ge=0, le=100)
    resolution_status: ResolutionStatusEnum
    resolution_confidence: float = Field(..., ge=0.0, le=1.0)
    metric_scores: MetricScores
    communication_details: Optional[CommunicationDetails] = None
    flagged_issues: List[FlaggedIssue] = []
    redaction_log: List[RedactionLogEntry] = []
    judge_agreement: Optional[dict] = {}
    stt_stats: Optional[dict] = {}
    top_topics_tfidf: List[str] = []
    strengths: List[str] = []
    weaknesses: List[str] = []
    recommended_improvements: List[str] = []
    final_verdict: str
    transcript: Optional[List[TranscriptTurn]] = None
    created_at: Optional[str] = None

class RAGQueryRequest(BaseModel):
    query: str
    top_k: int = 4
    customer_id: Optional[str] = None

class RAGQueryResponse(BaseModel):
    answer: str
    retrieved_calls: List[Dict[str, Any]]

class STTBenchmarkModelResult(BaseModel):
    model_name: str
    wer: float
    cer: float
    semantic_similarity: float
    rtf: float
    processing_time_sec: float
    ner_f1: float
    transcription_text: str

class STTBenchmarkResponse(BaseModel):
    audio_duration_sec: float
    reference_text: str
    results: List[STTBenchmarkModelResult]
