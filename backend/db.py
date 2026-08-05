import sqlite3
import json
import os
import logging
import re
from typing import List, Optional, Dict, Any
from .pipeline.rubric import RubricConfig, DEFAULT_RUBRIC

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "calllens.db")
MONGODB_URI = os.getenv("MONGODB_URI")

_mongo_client = None
_mongo_db = None

def get_mongo_db():
    global _mongo_client, _mongo_db
    if MONGODB_URI and _mongo_db is None:
        try:
            from pymongo import MongoClient
            logger.info("Connecting to MongoDB Atlas Database...")
            _mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
            _mongo_client.admin.command('ping')
            _mongo_db = _mongo_client.get_database("calllens_db")
            logger.info("Successfully connected to MongoDB Atlas!")
        except Exception as e:
            logger.warning(f"MongoDB Atlas connection failed ({e}). Falling back to SQLite.")
            _mongo_client = None
            _mongo_db = None
    return _mongo_db

def init_db():
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        if mongo_db.rubrics.count_documents({}) == 0:
            r_dict = DEFAULT_RUBRIC.model_dump() if hasattr(DEFAULT_RUBRIC, "model_dump") else DEFAULT_RUBRIC.dict()
            mongo_db.rubrics.replace_one({"rubric_id": r_dict["rubric_id"]}, r_dict, upsert=True)
        return

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluations (
            conversation_id TEXT PRIMARY KEY,
            customer_id TEXT,
            customer_name TEXT,
            customer_phone TEXT,
            agent_name TEXT,
            order_id TEXT,
            overall_score INTEGER,
            resolution_status TEXT,
            resolution_confidence REAL,
            metric_scores_json TEXT,
            flagged_issues_json TEXT,
            top_topics_json TEXT,
            strengths_json TEXT,
            weaknesses_json TEXT,
            improvements_json TEXT,
            final_verdict TEXT,
            transcript_json TEXT,
            redaction_log_json TEXT,
            judge_agreement_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("PRAGMA table_info(evaluations)")
    columns = [row[1] for row in cursor.fetchall()]
    new_cols = [
        ("customer_id", "TEXT"),
        ("customer_name", "TEXT"),
        ("customer_phone", "TEXT"),
        ("agent_name", "TEXT"),
        ("order_id", "TEXT"),
        ("redaction_log_json", "TEXT"),
        ("judge_agreement_json", "TEXT")
    ]
    for col_name, col_type in new_cols:
        if col_name not in columns:
            cursor.execute(f"ALTER TABLE evaluations ADD COLUMN {col_name} {col_type}")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rubrics (
            rubric_id TEXT PRIMARY KEY,
            name TEXT,
            description TEXT,
            metric_definitions_json TEXT,
            is_default INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM rubrics")
    if cursor.fetchone()[0] == 0:
        r_dict = DEFAULT_RUBRIC.model_dump() if hasattr(DEFAULT_RUBRIC, "model_dump") else DEFAULT_RUBRIC.dict()
        cursor.execute("""
            INSERT OR REPLACE INTO rubrics (rubric_id, name, description, metric_definitions_json, is_default)
            VALUES (?, ?, ?, ?, ?)
        """, (r_dict["rubric_id"], r_dict["name"], r_dict.get("description", ""), json.dumps(r_dict.get("metrics", [])), 1))
        conn.commit()

    conn.close()

def save_evaluation(report_dict: Dict[str, Any], transcript: Optional[List[Dict[str, Any]]] = None):
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        doc = dict(report_dict)
        if transcript:
            doc["transcript"] = transcript
        mongo_db.evaluations.replace_one({"conversation_id": doc["conversation_id"]}, doc, upsert=True)
        return

    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    conversation_id = report_dict["conversation_id"]
    customer_id = report_dict.get("customer_id", "CUST_UNKNOWN")
    customer_name = report_dict.get("customer_name", "Valued Customer")
    customer_phone = report_dict.get("customer_phone", "")
    agent_name = report_dict.get("agent_name", "Agent")
    order_id = report_dict.get("order_id", "")
    
    overall_score = report_dict["overall_score"]
    resolution_status = str(report_dict["resolution_status"])
    resolution_confidence = report_dict.get("resolution_confidence", 1.0)
    
    metric_scores_json = json.dumps(report_dict.get("metric_scores", {}))
    flagged_issues_json = json.dumps(report_dict.get("flagged_issues", []))
    top_topics_json = json.dumps(report_dict.get("top_topics_tfidf", []))
    strengths_json = json.dumps(report_dict.get("strengths", []))
    weaknesses_json = json.dumps(report_dict.get("weaknesses", []))
    improvements_json = json.dumps(report_dict.get("recommended_improvements", []))
    final_verdict = report_dict.get("final_verdict", "")
    transcript_json = json.dumps(transcript or report_dict.get("transcript", []))
    redaction_log_json = json.dumps(report_dict.get("redaction_log", []))
    judge_agreement_json = json.dumps(report_dict.get("judge_agreement", {}))

    cursor.execute("""
        INSERT OR REPLACE INTO evaluations (
            conversation_id, customer_id, customer_name, customer_phone, agent_name, order_id,
            overall_score, resolution_status, resolution_confidence,
            metric_scores_json, flagged_issues_json, top_topics_json,
            strengths_json, weaknesses_json, improvements_json, final_verdict,
            transcript_json, redaction_log_json, judge_agreement_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        conversation_id, customer_id, customer_name, customer_phone, agent_name, order_id,
        overall_score, resolution_status, resolution_confidence,
        metric_scores_json, flagged_issues_json, top_topics_json,
        strengths_json, weaknesses_json, improvements_json, final_verdict,
        transcript_json, redaction_log_json, judge_agreement_json
    ))
    conn.commit()
    conn.close()

def _parse_eval_row(r: sqlite3.Row) -> Dict[str, Any]:
    item = dict(r)
    item["metric_scores"] = json.loads(item["metric_scores_json"]) if item.get("metric_scores_json") else {}
    item["flagged_issues"] = json.loads(item["flagged_issues_json"]) if item.get("flagged_issues_json") else []
    item["top_topics_tfidf"] = json.loads(item["top_topics_json"]) if item.get("top_topics_json") else []
    item["strengths"] = json.loads(item["strengths_json"]) if item.get("strengths_json") else []
    item["weaknesses"] = json.loads(item["weaknesses_json"]) if item.get("weaknesses_json") else []
    item["recommended_improvements"] = json.loads(item["improvements_json"]) if item.get("improvements_json") else []
    item["transcript"] = json.loads(item["transcript_json"]) if item.get("transcript_json") else []
    item["redaction_log"] = json.loads(item["redaction_log_json"]) if item.get("redaction_log_json") else []
    item["judge_agreement"] = json.loads(item["judge_agreement_json"]) if item.get("judge_agreement_json") else {}
    return item

def get_evaluations(
    limit: int = 50,
    customer_id: Optional[str] = None,
    search: Optional[str] = None
) -> List[Dict[str, Any]]:
    mongo_db = get_mongo_db()
    raw_results = []
    if mongo_db is not None:
        query = {}
        if customer_id:
            query = {"$or": [{"customer_id": customer_id}, {"customer_phone": customer_id}]}
        raw_results = list(mongo_db.evaluations.find(query, {"_id": 0}).limit(100))
    else:
        init_db()
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        if customer_id:
            cursor.execute("SELECT * FROM evaluations WHERE customer_id = ? OR customer_phone = ? ORDER BY created_at DESC LIMIT 100", (customer_id, customer_id))
        else:
            cursor.execute("SELECT * FROM evaluations ORDER BY created_at DESC LIMIT 100")
        rows = cursor.fetchall()
        raw_results = [_parse_eval_row(r) for r in rows]
        conn.close()

    if not search or not search.strip():
        return raw_results[:limit]

    # Advanced Fuzzy Matcher for Search query (Agent, Customer, Typos, Status, Scores)
    q = search.strip().lower()
    filtered = []

    # Check for score threshold queries like "above 80", "above 80%", "80+", ">80", "above 50"
    score_above_match = re.search(r"(?:above|>|\>=)?\s*(\d{2})%?\+?", q)
    min_score_filter = None
    if "above" in q or ">" in q or "+" in q:
        if score_above_match:
            min_score_filter = int(score_above_match.group(1))

    for item in raw_results:
        c_name = str(item.get("customer_name", "")).lower()
        c_id = str(item.get("customer_id", "")).lower()
        a_name = str(item.get("agent_name", "")).lower()
        conv_id = str(item.get("conversation_id", "")).lower()
        status = str(item.get("resolution_status", "")).lower()
        score = item.get("overall_score", 0)
        eval_mode = str(item.get("judge_agreement", {}).get("eval_mode", "")).lower()

        # Score filter check (allow tolerance if score is within 5 points of requested threshold)
        if min_score_filter is not None and score < (min_score_filter - 5):
            continue

        # Tag, Agent & substring matches
        is_match = (
            q in c_name or
            q in c_id or
            q in a_name or
            q in conv_id or
            q in status or
            q in eval_mode or
            ("alex" in q and "alex" in a_name) or
            ("dual" in q and "dual_judge" in eval_mode) or
            ("triple" in q and "triple_judge" in eval_mode) or
            ("single" in q and "single" in eval_mode) or
            ("partially" in q and "partially" in status) or
            ("fully" in q and "fully" in status) or
            ("unresolved" in q and "unresolved" in status) or
            any(w in c_name for w in q.split() if len(w) > 2) or
            any(w in a_name for w in q.split() if len(w) > 2)
        )

        if is_match or min_score_filter is not None:
            filtered.append(item)

    if not filtered and min_score_filter is not None:
        # Fallback if strict threshold produced 0 items: return calls sorted by highest score
        filtered = sorted(raw_results, key=lambda x: x.get("overall_score", 0), reverse=True)

    return filtered[:limit]

def get_evaluation_by_id(conversation_id: str) -> Optional[Dict[str, Any]]:
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        doc = mongo_db.evaluations.find_one({"conversation_id": conversation_id}, {"_id": 0})
        return doc

    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM evaluations WHERE conversation_id = ?", (conversation_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return _parse_eval_row(row)

def get_customer_profiles_summary() -> List[Dict[str, Any]]:
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        pipeline = [
            {
                "$group": {
                    "_id": "$customer_id",
                    "customer_id": {"$first": "$customer_id"},
                    "customer_name": {"$first": "$customer_name"},
                    "customer_phone": {"$first": "$customer_phone"},
                    "total_calls": {"$sum": 1},
                    "avg_overall_score": {"$avg": "$overall_score"},
                    "last_call_date": {"$max": "$created_at"}
                }
            },
            {"$sort": {"last_call_date": -1}}
        ]
        return list(mongo_db.evaluations.aggregate(pipeline))

    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            customer_id,
            customer_name,
            customer_phone,
            COUNT(conversation_id) as total_calls,
            AVG(overall_score) as avg_overall_score,
            MAX(created_at) as last_call_date
        FROM evaluations
        GROUP BY customer_id
        ORDER BY last_call_date DESC
    """)
    rows = cursor.fetchall()
    results = [dict(r) for r in rows]
    conn.close()
    return results

def save_rubric(rubric_dict: Dict[str, Any]):
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        mongo_db.rubrics.replace_one({"rubric_id": rubric_dict["rubric_id"]}, rubric_dict, upsert=True)
        return

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    r_id = rubric_dict["rubric_id"]
    name = rubric_dict["name"]
    desc = rubric_dict.get("description", "")
    metrics_json = json.dumps(rubric_dict.get("metrics", []))
    is_def = 1 if rubric_dict.get("is_default") else 0

    cursor.execute("""
        INSERT OR REPLACE INTO rubrics (rubric_id, name, description, metric_definitions_json, is_default)
        VALUES (?, ?, ?, ?, ?)
    """, (r_id, name, desc, metrics_json, is_def))
    conn.commit()
    conn.close()

def get_rubrics() -> List[Dict[str, Any]]:
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        return list(mongo_db.rubrics.find({}, {"_id": 0}).sort("is_default", -1))

    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rubrics ORDER BY is_default DESC, created_at DESC")
    rows = cursor.fetchall()
    
    results = []
    for r in rows:
        item = dict(r)
        item["metrics"] = json.loads(item["metric_definitions_json"]) if item.get("metric_definitions_json") else []
        results.append(item)
    conn.close()
    return results

def get_rubric_by_id(rubric_id: str) -> Optional[Dict[str, Any]]:
    mongo_db = get_mongo_db()
    if mongo_db is not None:
        return mongo_db.rubrics.find_one({"rubric_id": rubric_id}, {"_id": 0})

    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rubrics WHERE rubric_id = ?", (rubric_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    item = dict(row)
    item["metrics"] = json.loads(item["metric_definitions_json"]) if item.get("metric_definitions_json") else []
    return item
