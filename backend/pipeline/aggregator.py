import logging
from typing import Dict, Any, List, Optional
from ..schemas import EvaluationReport, MetricScores, CommunicationDetails, FlaggedIssue, RedactionLogEntry, ResolutionStatusEnum
from .rubric import RubricConfig, DEFAULT_RUBRIC

logger = logging.getLogger(__name__)

def aggregate_evaluation_report(
    conversation_id: str,
    transcript_turns: List[Dict[str, Any]],
    nlp_results: Dict[str, Any],
    llm_judge_results: Dict[str, Any],
    redaction_logs: List[Dict[str, Any]] = None,
    rubric: Optional[RubricConfig] = None
) -> EvaluationReport:
    rubric = rubric or DEFAULT_RUBRIC

    # Extract LLM Judge metric scores
    judge_metrics = llm_judge_results.get("metric_scores", {})
    res_status = llm_judge_results.get("resolution_status", "Fully Resolved")
    res_conf = float(llm_judge_results.get("resolution_confidence", 0.90))

    # Incorporate NLP fallback scores if judge metric missing
    intent_rec = int(judge_metrics.get("intent_recognition", 80))
    concern_cov = int(judge_metrics.get("concern_coverage", 80))
    res_qual = int(judge_metrics.get("resolution_quality", 80))
    comm_qual = int(judge_metrics.get("communication_quality", 85))
    flow_coh = int(llm_judge_results.get("flow_coherence_score", 80))

    resp_rel = int(nlp_results.get("embeddings", {}).get("response_relevance_score", 80))
    sent_traj = int(nlp_results.get("sentiment", {}).get("trajectory_score", 75))
    rep_penalty = int(nlp_results.get("embeddings", {}).get("repetition_penalty_score", 100))
    corr_const = int(nlp_results.get("consistency", {}).get("correctness_consistency_score", 100))
    sem_align = int(nlp_results.get("topics", {}).get("semantic_alignment_score", 75))

    scores_dict = {
        "intent_recognition": intent_rec,
        "concern_coverage": concern_cov,
        "resolution_quality": res_qual,
        "communication_quality": comm_qual,
        "response_relevance": resp_rel,
        "flow_coherence": flow_coh,
        "sentiment_trajectory": sent_traj,
        "repetition_penalty": rep_penalty,
        "correctness_consistency": corr_const,
        "semantic_alignment": sem_align
    }

    # Add custom metrics from judge if present
    for k, v in judge_metrics.items():
        if k not in scores_dict:
            scores_dict[k] = int(v)

    # Weighted Score calculation using active Rubric weights
    weighted_sum = 0.0
    total_weight = 0.0

    for m in rubric.metrics:
        val = scores_dict.get(m.id, 80)
        weighted_sum += val * (m.weight / 100.0)
        total_weight += m.weight

    if total_weight > 0:
        overall_score = max(0, min(100, int(round(weighted_sum * (100.0 / total_weight)))))
    else:
        overall_score = 80

    # Consolidate Flagged Issues
    flagged_issues: List[FlaggedIssue] = []

    for rep in nlp_results.get("embeddings", {}).get("flagged_repetitions", []):
        flagged_issues.append(FlaggedIssue(
            type="repetition",
            turn=rep["turn"],
            text=rep["text"],
            description=rep.get("description", "Repeated customer question/concern")
        ))

    for con in nlp_results.get("consistency", {}).get("flagged_contradictions", []):
        flagged_issues.append(FlaggedIssue(
            type="contradiction",
            turn=con["turn"],
            text=con["text"],
            description=con.get("description", "Factual contradiction in agent claims")
        ))

    for sent in nlp_results.get("sentiment", {}).get("turn_sentiments", []):
        if sent["label"] == "negative" and sent["score"] <= -0.5:
            flagged_issues.append(FlaggedIssue(
                type="negative_sentiment",
                turn=sent["turn_index"],
                text=sent["text"],
                description=f"High customer dissatisfaction (score: {sent['score']})"
            ))

    metric_scores = MetricScores(
        intent_recognition=scores_dict.get("intent_recognition", 80),
        concern_coverage=scores_dict.get("concern_coverage", 80),
        resolution_quality=scores_dict.get("resolution_quality", 80),
        communication_quality=scores_dict.get("communication_quality", 85),
        response_relevance=scores_dict.get("response_relevance", 80),
        flow_coherence=scores_dict.get("flow_coherence", 80),
        sentiment_trajectory=scores_dict.get("sentiment_trajectory", 75),
        repetition_penalty=scores_dict.get("repetition_penalty", 100),
        correctness_consistency=scores_dict.get("correctness_consistency", 100),
        semantic_alignment=scores_dict.get("semantic_alignment", 75)
    )

    comm_details_raw = llm_judge_results.get("communication_details", {})
    comm_details = CommunicationDetails(
        clarity=comm_details_raw.get("clarity", comm_qual),
        professionalism=comm_details_raw.get("professionalism", 90),
        politeness=comm_details_raw.get("politeness", 90),
        empathy=comm_details_raw.get("empathy", comm_qual)
    )

    top_topics = nlp_results.get("topics", {}).get("top_topics_tfidf", [])
    strengths = llm_judge_results.get("strengths", ["Clear professional tone"])
    weaknesses = llm_judge_results.get("weaknesses", [])
    improvements = llm_judge_results.get("recommended_improvements", [])
    verdict = llm_judge_results.get("final_verdict", "Evaluation completed successfully.")
    judge_agreement = llm_judge_results.get("judge_agreement", {})

    red_log_models = []
    if redaction_logs:
        for r in redaction_logs:
            red_log_models.append(RedactionLogEntry(
                entity_type=r.get("entity_type", "PII"),
                masked_pattern=r.get("masked_pattern", "[REDACTED]"),
                turn_index=r.get("turn_index")
            ))

    try:
        status_enum = ResolutionStatusEnum(res_status)
    except Exception:
        status_enum = ResolutionStatusEnum.FULLY_RESOLVED

    return EvaluationReport(
        conversation_id=conversation_id,
        overall_score=overall_score,
        resolution_status=status_enum,
        resolution_confidence=res_conf,
        metric_scores=metric_scores,
        communication_details=comm_details,
        flagged_issues=flagged_issues,
        redaction_log=red_log_models,
        judge_agreement=judge_agreement,
        top_topics_tfidf=top_topics,
        strengths=strengths,
        weaknesses=weaknesses,
        recommended_improvements=improvements,
        final_verdict=verdict,
        transcript=transcript_turns
    )
