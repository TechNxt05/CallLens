import sys
import json
import asyncio

sys.path.insert(0, '.')
from backend.main import app, evaluate_conversation
from backend.pipeline.rag import RAGEngine
from backend.schemas import EvaluationReport

sample_call_refund = """Agent: Thank you for calling UrbanTech Customer Support, my name is Sarah.
Customer: Hi Sarah, I asked for a refund of $149 for my returned smartwatch order ORD-44321 two weeks ago.
Agent: Looking at our system, the refund of $149 was approved yesterday. Standard policy takes 3 to 5 business days.
Agent: Actually, let me double check... Oh, the refund will take 10 business days to reach your account.
Customer: Why did you change from 3 to 5 days to 10 days?
Agent: Standard domestic cards take 3 to 5 days, so yours will take 3 to 5 business days."""

sample_call_shipping = """Agent: Thank you for calling SwiftCare Support, my name is Alex.
Customer: Hi Alex, I need an update on my wireless headset order ORD-98765.
Agent: Your order ORD-98765 has passed quality check and is out for express delivery today free of cost.
Customer: That is great news, thank you!"""

async def run_tests():
    print("==========================================================")
    print("TEST 1: Ingesting Sample Calls for RAG Search Engine")
    print("==========================================================")

    rep1: EvaluationReport = await evaluate_conversation(
        file=None,
        transcript_text=sample_call_refund,
        customer_id="CUST-44321",
        customer_name="David Miller",
        agent_name="Sarah (Agent)",
        order_id="ORD-44321"
    )
    print(f"Refund Call Ingested: ID={rep1.conversation_id}, Score={rep1.overall_score}, Status={rep1.resolution_status}")

    rep2: EvaluationReport = await evaluate_conversation(
        file=None,
        transcript_text=sample_call_shipping,
        customer_id="CUST-98765",
        customer_name="Emily Davis",
        agent_name="Alex (Agent)",
        order_id="ORD-98765"
    )
    print(f"Shipping Call Ingested: ID={rep2.conversation_id}, Score={rep2.overall_score}, Status={rep2.resolution_status}")

    print("\n==========================================================")
    print("TEST 2: Executing RAG Queries on Stored Database")
    print("==========================================================")

    rag = RAGEngine()

    # RAG Query A: Refund timeline policy contradiction
    res_a = rag.query("Show me calls where the agent contradicted refund policy timelines or business day estimates.")
    print("\n[Query A Answer]:\n", res_a["answer"])
    print("\n[Retrieved Calls Count]:", len(res_a["retrieved_calls"]))
    assert len(res_a["retrieved_calls"]) > 0

    # RAG Query B: Specific Customer query
    res_b = rag.query("What was the outcome of Emily Davis's call about order ORD-98765?")
    print("\n[Query B Answer]:\n", res_b["answer"])
    assert len(res_b["retrieved_calls"]) > 0

    print("\nPASSED: MongoDB Atlas / SQLite RAG Call Intelligence Engine verified successfully!")

if __name__ == "__main__":
    asyncio.run(run_tests())
