import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class RubricMetric(BaseModel):
    id: str
    name: str
    weight: float  # Percentage (0-100)
    prompt_instruction: str
    is_custom: bool = False

class RubricConfig(BaseModel):
    rubric_id: str
    name: str
    description: str = ""
    metrics: List[RubricMetric]
    is_default: bool = False

DEFAULT_METRICS = [
    RubricMetric(
        id="intent_recognition",
        name="Intent Recognition",
        weight=10.0,
        prompt_instruction="Evaluate how accurately the agent recognized the customer's intent and core query.",
        is_custom=False
    ),
    RubricMetric(
        id="concern_coverage",
        name="Concern Coverage",
        weight=12.0,
        prompt_instruction="Evaluate whether all customer concerns, questions, and details were addressed.",
        is_custom=False
    ),
    RubricMetric(
        id="resolution_quality",
        name="Resolution Quality",
        weight=18.0,
        prompt_instruction="Evaluate the completeness and correctness of the problem resolution provided.",
        is_custom=False
    ),
    RubricMetric(
        id="communication_quality",
        name="Communication Quality",
        weight=12.0,
        prompt_instruction="Evaluate clarity, professionalism, politeness, and empathy of the agent.",
        is_custom=False
    ),
    RubricMetric(
        id="response_relevance",
        name="Response Relevance",
        weight=10.0,
        prompt_instruction="Evaluate whether agent responses were directly relevant to customer queries.",
        is_custom=False
    ),
    RubricMetric(
        id="flow_coherence",
        name="Flow & Coherence",
        weight=8.0,
        prompt_instruction="Evaluate conversation flow, smooth transitions, and absence of interruptions.",
        is_custom=False
    ),
    RubricMetric(
        id="sentiment_trajectory",
        name="Sentiment Trajectory",
        weight=10.0,
        prompt_instruction="Evaluate improvement in customer sentiment from call start to completion.",
        is_custom=False
    ),
    RubricMetric(
        id="repetition_penalty",
        name="Repetition Penalty",
        weight=8.0,
        prompt_instruction="Evaluate absence of unaddressed customer repeated questions.",
        is_custom=False
    ),
    RubricMetric(
        id="correctness_consistency",
        name="Correctness & Consistency",
        weight=8.0,
        prompt_instruction="Evaluate absence of contradicting factual statements or policy timeline errors.",
        is_custom=False
    ),
    RubricMetric(
        id="semantic_alignment",
        name="Semantic Alignment",
        weight=4.0,
        prompt_instruction="Evaluate topic alignment between customer queries and agent explanations.",
        is_custom=False
    )
]

DEFAULT_RUBRIC = RubricConfig(
    rubric_id="default_cs_rubric",
    name="Default Customer Service Rubric",
    description="Standard 10-metric weighted scorecard for general customer support calls",
    metrics=DEFAULT_METRICS,
    is_default=True
)

def validate_rubric_weights(metrics: List[RubricMetric]) -> Tuple[bool, float]:
    total = sum(m.weight for m in metrics)
    return abs(total - 100.0) < 0.1, round(total, 2)
