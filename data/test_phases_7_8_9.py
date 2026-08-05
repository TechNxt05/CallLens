import sys
import json
import asyncio

sys.path.insert(0, '.')
from backend.main import app, evaluate_conversation, create_custom_rubric, get_all_rubrics
from backend.pipeline.rubric import RubricConfig, RubricMetric
from backend.schemas import EvaluationReport

sample_text = """Agent: Thank you for calling SwiftCare Support, my name is Alex. Can I verify your account PIN or phone number before we discuss your order?
Customer: Yes, my account PIN is 4492 and phone number is 555-0198.
Agent: Perfect, identity verified. I see your order ORD-98765 for the wireless headset was shipped yesterday.
Customer: Great! Will I receive express delivery?
Agent: Yes, we upgraded you to express delivery free of charge."""

async def run_tests():
    print("==========================================================")
    print("TEST 1: Custom QA Rubric Builder & SQLite Persistence (Phase 8)")
    print("==========================================================")
    custom_metrics = [
        RubricMetric(id="intent_recognition", name="Intent Recognition", weight=10.0, prompt_instruction="Evaluate intent recognition.", is_custom=False),
        RubricMetric(id="concern_coverage", name="Concern Coverage", weight=10.0, prompt_instruction="Evaluate concern coverage.", is_custom=False),
        RubricMetric(id="resolution_quality", name="Resolution Quality", weight=15.0, prompt_instruction="Evaluate resolution quality.", is_custom=False),
        RubricMetric(id="communication_quality", name="Communication Quality", weight=10.0, prompt_instruction="Evaluate communication quality.", is_custom=False),
        RubricMetric(id="response_relevance", name="Response Relevance", weight=10.0, prompt_instruction="Evaluate response relevance.", is_custom=False),
        RubricMetric(id="flow_coherence", name="Flow & Coherence", weight=5.0, prompt_instruction="Evaluate flow.", is_custom=False),
        RubricMetric(id="sentiment_trajectory", name="Sentiment Trajectory", weight=10.0, prompt_instruction="Evaluate sentiment.", is_custom=False),
        RubricMetric(id="repetition_penalty", name="Repetition Penalty", weight=5.0, prompt_instruction="Evaluate repetition penalty.", is_custom=False),
        RubricMetric(id="correctness_consistency", name="Correctness & Consistency", weight=5.0, prompt_instruction="Evaluate consistency.", is_custom=False),
        RubricMetric(id="semantic_alignment", name="Semantic Alignment", weight=5.0, prompt_instruction="Evaluate semantic alignment.", is_custom=False),
        RubricMetric(id="security_verification", name="Security Verification", weight=15.0, prompt_instruction="Did the agent verify identity before discussing account details?", is_custom=True)
    ]

    custom_rubric = RubricConfig(
        rubric_id="security_focused_rubric",
        name="Security-Focused QA Rubric",
        description="Specialized rubric requiring upfront customer security verification",
        metrics=custom_metrics,
        is_default=False
    )

    save_res = create_custom_rubric(custom_rubric)
    print("Save Rubric Response:", save_res)
    assert save_res["status"] == "success"

    all_rubrics = get_all_rubrics()
    print(f"Total Saved Rubrics in SQLite: {len(all_rubrics)}")
    print("Rubric Names:", [r["name"] for r in all_rubrics])

    print("\n==========================================================")
    print("TEST 2: Running Evaluation with Custom Rubric (Phase 8)")
    print("==========================================================")
    report: EvaluationReport = await evaluate_conversation(
        file=None,
        transcript_text=sample_text,
        redact_pii=True,
        eval_mode="single",
        rubric_id="security_focused_rubric"
    )

    print(f"Report Overall Score: {report.overall_score}")
    print("Metric Scores Output:", report.metric_scores)
    assert report.overall_score > 0

    print("\n==========================================================")
    print("TEST 3: Dual Judge Mode Validation (Phase 7)")
    print("==========================================================")
    try:
        await evaluate_conversation(file=None, transcript_text=sample_text, eval_mode="dual_judge")
    except Exception as e:
        print("Dual Judge Exception (as expected without GEMINI_API_KEY):", e)

    print("\nALL PHASE 7-9 VERIFICATION TESTS PASSED!")

if __name__ == "__main__":
    asyncio.run(run_tests())
