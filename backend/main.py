import os
import uuid
import shutil
import tempfile
import logging
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

from .schemas import (
    IngestResponse, EvaluationReport, STTBenchmarkResponse,
    TranscriptTurn, RAGQueryRequest, RAGQueryResponse
)
from .pipeline.stt import WhisperTranscriber
from .pipeline.diarization import PyannoteDiarizer
from .pipeline.merge import align_stt_and_diarization, assign_roles, parse_text_transcript
from .pipeline.redaction import PIIRedactor
from .pipeline.sentiment import SentimentAnalyzer
from .pipeline.ner import EntityExtractor
from .pipeline.topics import TopicExtractor
from .pipeline.embeddings import EmbeddingAnalyzer
from .pipeline.consistency import ConsistencyChecker
from .pipeline.llm_judge import LLMJudge
from .pipeline.rubric import RubricConfig, DEFAULT_RUBRIC, validate_rubric_weights
from .pipeline.aggregator import aggregate_evaluation_report
from .pipeline.rag import RAGEngine
from .stt_benchmark.compare_models import STTBenchmarkRunner
from .db import (
    init_db, save_evaluation, get_evaluations, get_evaluation_by_id,
    save_rubric, get_rubrics, get_rubric_by_id, get_customer_profiles_summary
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CallLens")

app = FastAPI(
    title="CallLens CS Conversation & STT Evaluation API",
    version="1.0.0",
    description="Automated Customer Support Call Quality Scoring, MongoDB Atlas / SQLite Storage, RAG Call Intelligence Chatbot, Multi-Provider LLM Judge, and STT Benchmarking Platform"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

@app.on_event("startup")
def startup_db():
    init_db()

# Lazy Singleton Pattern for Instant Fast Startup on Render (prevents 502 Bad Gateway)
_pii_redactor = None
_sentiment_analyzer = None
_entity_extractor = None
_topic_extractor = None
_embedding_analyzer = None
_consistency_checker = None
_llm_judge = None
_rag_engine = None
_benchmark_runner = None

def get_pii_redactor():
    global _pii_redactor
    if _pii_redactor is None:
        _pii_redactor = PIIRedactor()
    return _pii_redactor

def get_sentiment_analyzer():
    global _sentiment_analyzer
    if _sentiment_analyzer is None:
        _sentiment_analyzer = SentimentAnalyzer()
    return _sentiment_analyzer

def get_entity_extractor():
    global _entity_extractor
    if _entity_extractor is None:
        _entity_extractor = EntityExtractor()
    return _entity_extractor

def get_topic_extractor():
    global _topic_extractor
    if _topic_extractor is None:
        _topic_extractor = TopicExtractor()
    return _topic_extractor

def get_embedding_analyzer():
    global _embedding_analyzer
    if _embedding_analyzer is None:
        _embedding_analyzer = EmbeddingAnalyzer()
    return _embedding_analyzer

def get_consistency_checker():
    global _consistency_checker
    if _consistency_checker is None:
        _consistency_checker = ConsistencyChecker()
    return _consistency_checker

def get_llm_judge():
    global _llm_judge
    if _llm_judge is None:
        _llm_judge = LLMJudge()
    return _llm_judge

def get_rag_engine():
    global _rag_engine
    if _rag_engine is None:
        _rag_engine = RAGEngine()
    return _rag_engine

def get_benchmark_runner():
    global _benchmark_runner
    if _benchmark_runner is None:
        _benchmark_runner = STTBenchmarkRunner()
    return _benchmark_runner

def _str_val(val: Any, default: str = "") -> str:
    if val is None:
        return default
    if hasattr(val, "default"):
        return str(val.default)
    return str(val)

@app.api_route("/", methods=["GET", "HEAD"])
def root():
    return {
        "message": "CallLens API is online. Deployable on Render & Vercel.",
        "docs_url": "/docs"
    }

@app.api_route("/health", methods=["GET", "HEAD"])
def health_check():
    groq_key = bool(os.getenv("GROQ_API_KEY"))
    hf_token = bool(os.getenv("HF_TOKEN"))
    gemini_key = bool(os.getenv("GEMINI_API_KEY"))
    mongo_uri = bool(os.getenv("MONGODB_URI"))
    return {
        "status": "healthy",
        "groq_api_configured": groq_key,
        "gemini_api_configured": gemini_key,
        "hf_token_configured": hf_token,
        "mongodb_atlas_configured": mongo_uri,
        "ollama_host": os.getenv("OLLAMA_HOST", "http://localhost:11434")
    }

@app.post("/ingest", response_model=IngestResponse)
async def ingest_audio_or_text(
    file: Optional[UploadFile] = File(None),
    transcript_text: Optional[str] = Form(None)
):
    conversation_id = f"conv_{uuid.uuid4().hex[:8]}"

    if file:
        temp_dir = tempfile.mkdtemp()
        temp_audio_path = os.path.join(temp_dir, file.filename)
        with open(temp_audio_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        try:
            transcriber = WhisperTranscriber()
            stt_data = transcriber.transcribe(temp_audio_path)

            diarizer = PyannoteDiarizer()
            diarization_segments = diarizer.diarize(temp_audio_path)

            grouped_turns = align_stt_and_diarization(stt_data, diarization_segments)
            role_tagged = assign_roles(grouped_turns)

            agent_count = sum(1 for t in role_tagged if t["role"] == "agent")
            customer_count = sum(1 for t in role_tagged if t["role"] == "customer")

            return IngestResponse(
                conversation_id=conversation_id,
                turns=[TranscriptTurn(**t) for t in role_tagged],
                total_turns=len(role_tagged),
                agent_turn_count=agent_count,
                customer_turn_count=customer_count,
                audio_duration=stt_data.get("duration")
            )
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    elif transcript_text:
        role_tagged = parse_text_transcript(transcript_text)
        agent_count = sum(1 for t in role_tagged if t["role"] == "agent")
        customer_count = sum(1 for t in role_tagged if t["role"] == "customer")

        return IngestResponse(
            conversation_id=conversation_id,
            turns=[TranscriptTurn(**t) for t in role_tagged],
            total_turns=len(role_tagged),
            agent_turn_count=agent_count,
            customer_turn_count=customer_count,
            audio_duration=None
        )
    else:
        raise HTTPException(status_code=400, detail="Must provide either an audio file or transcript_text.")

@app.post("/evaluate", response_model=EvaluationReport)
async def evaluate_conversation(
    file: Optional[UploadFile] = File(None),
    transcript_text: Optional[str] = Form(None),
    customer_id: Optional[str] = Form(None),
    customer_name: Optional[str] = Form(None),
    agent_name: Optional[str] = Form(None),
    order_id: Optional[str] = Form(None),
    redact_pii: bool = Form(True),
    eval_mode: str = Form("single"),
    rubric_id: str = Form("default_cs_rubric")
):
    """
    Run complete evaluation with MongoDB Atlas / SQLite storage & metadata tracking.
    """
    str_rubric_id = _str_val(rubric_id, "default_cs_rubric")
    str_eval_mode = _str_val(eval_mode, "single")
    bool_redact_pii = True if str(redact_pii).lower() in ["true", "1", "yes"] else False

    # 1. Ingest turn representation
    ingest_res = await ingest_audio_or_text(file=file, transcript_text=transcript_text)
    turns_dict = [t.dict() for t in ingest_res.turns]
    conv_id = ingest_res.conversation_id

    # 2. PII Redaction Pass
    redaction_logs = []
    if bool_redact_pii:
        turns_dict, redaction_logs = get_pii_redactor().redact_transcript(turns_dict)

    # 3. Active Rubric Lookup
    rubric_dict = get_rubric_by_id(str_rubric_id)
    if rubric_dict:
        active_rubric = RubricConfig(**rubric_dict)
    else:
        active_rubric = DEFAULT_RUBRIC

    # 4. Parallel NLP Layer & Auto Entity Extraction for Metadata
    sent_res = get_sentiment_analyzer().compute_sentiment_trajectory(turns_dict)
    topic_res = get_topic_extractor().analyze_conversation_topics(turns_dict)
    emb_res = get_embedding_analyzer().analyze_relevance_and_repetition(turns_dict)
    const_res = get_consistency_checker().check_consistency(turns_dict)
    ner_res = get_entity_extractor().extract_conversation_entities(turns_dict)

    detected_order_id = _str_val(order_id, "")
    detected_phone = None
    for e in ner_res:
        if not detected_order_id and e.get("label") in ["ORDER_ID", "REF_ID"]:
            detected_order_id = e.get("text")
        if not detected_phone and e.get("label") == "PHONE_NUMBER":
            detected_phone = e.get("text")

    c_id = _str_val(customer_id, "")
    c_name = _str_val(customer_name, "")
    a_name = _str_val(agent_name, "")

    final_customer_id = c_id if c_id else (detected_phone if detected_phone else f"CUST_{uuid.uuid4().hex[:6].upper()}")
    final_customer_name = c_name if c_name else "Valued Customer"
    final_agent_name = a_name if a_name else "Alex (Agent)"

    nlp_context = {
        "sentiment": sent_res,
        "topics": topic_res,
        "embeddings": emb_res,
        "consistency": const_res,
        "entities": ner_res
    }

    # 5. Multi-Provider LLM Judge Layer
    try:
        judge_res = get_llm_judge().evaluate_conversation(
            turns_dict,
            nlp_context,
            eval_mode=str_eval_mode,
            rubric=active_rubric
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

    # 6. Score Aggregator
    report = aggregate_evaluation_report(
        conversation_id=conv_id,
        transcript_turns=turns_dict,
        nlp_results=nlp_context,
        llm_judge_results=judge_res,
        redaction_logs=redaction_logs,
        rubric=active_rubric
    )

    report.customer_id = final_customer_id
    report.customer_name = final_customer_name
    report.customer_phone = detected_phone
    report.agent_name = final_agent_name
    report.order_id = detected_order_id

    # 7. Persist to MongoDB Atlas / SQLite
    save_evaluation(report.dict())

    return report

@app.post("/chat", response_model=RAGQueryResponse)
def chat_rag_query(payload: RAGQueryRequest):
    """
    RAG Call Intelligence Endpoint: Query stored customer calls, transcripts, sentiment, and outcomes.
    """
    res = get_rag_engine().query(
        user_query=payload.query,
        top_k=payload.top_k,
        customer_id_filter=payload.customer_id
    )
    return RAGQueryResponse(**res)

@app.get("/rubrics")
def get_all_rubrics():
    return get_rubrics()

@app.post("/rubrics")
def create_custom_rubric(rubric: RubricConfig):
    is_valid, total = validate_rubric_weights(rubric.metrics)
    if not is_valid:
        raise HTTPException(status_code=400, detail=f"Rubric metric weights must sum to 100%. Current sum: {total}%")
    save_rubric(rubric.dict())
    return {"status": "success", "rubric_id": rubric.rubric_id}

@app.get("/customers")
def get_customer_summaries():
    return get_customer_profiles_summary()

@app.get("/customers/{customer_id}/history")
def get_customer_call_history(customer_id: str):
    return get_evaluations(limit=100, customer_id=customer_id)

@app.post("/benchmark", response_model=STTBenchmarkResponse)
async def benchmark_stt_models(
    file: UploadFile = File(...),
    reference_text: str = Form(...)
):
    temp_dir = tempfile.mkdtemp()
    temp_audio_path = os.path.join(temp_dir, file.filename)
    with open(temp_audio_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        res = get_benchmark_runner().benchmark_models(
            audio_path=temp_audio_path,
            reference_text=reference_text
        )
        return STTBenchmarkResponse(**res)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.get("/history")
def get_evaluation_history(limit: int = 50, customer_id: Optional[str] = None, search: Optional[str] = None):
    return get_evaluations(limit=limit, customer_id=customer_id, search=search)

@app.get("/evaluations/{conversation_id}")
def get_single_evaluation(conversation_id: str):
    res = get_evaluation_by_id(conversation_id)
    if not res:
        raise HTTPException(status_code=404, detail="Evaluation not found.")
    return res

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
