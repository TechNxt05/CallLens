import sys
import json
import asyncio

sys.path.insert(0, '.')
from backend.main import app, evaluate_conversation
from backend.db import get_customer_profiles_summary, get_evaluations
from backend.schemas import EvaluationReport

sample_text_call1 = """Agent: Thank you for calling SwiftCare, my name is Alex. How can I help you today?
Customer: Hi Alex, I am checking on my order ORD-10021. My phone is 555-9988.
Agent: I see order ORD-10021 is out for delivery. You will receive it by 3 PM.
Customer: Perfect, thanks!"""

sample_text_call2 = """Agent: Welcome back to SwiftCare, Alex speaking. How may I assist you?
Customer: Hi Alex, I called yesterday about order ORD-10021. My phone is 555-9988. I want to check warranty details.
Agent: Warranties are valid for 12 months from delivery date.
Customer: Thank you for clarifying."""

async def run_tests():
    print("==========================================================")
    print("TEST: Customer Call-by-Call Tracking & Database Persistence")
    print("==========================================================")

    # Call 1 for Customer 555-9988
    rep1: EvaluationReport = await evaluate_conversation(
        file=None,
        transcript_text=sample_text_call1,
        customer_id="CUST-555-9988",
        customer_name="Sarah Jenkins",
        agent_name="Alex (Agent)",
        order_id="ORD-10021"
    )
    print(f"Call 1 Saved: Conversation ID={rep1.conversation_id}, Customer={rep1.customer_name} ({rep1.customer_id}), Score={rep1.overall_score}")

    # Call 2 for Same Customer 555-9988
    rep2: EvaluationReport = await evaluate_conversation(
        file=None,
        transcript_text=sample_text_call2,
        customer_id="CUST-555-9988",
        customer_name="Sarah Jenkins",
        agent_name="Alex (Agent)",
        order_id="ORD-10021"
    )
    print(f"Call 2 Saved: Conversation ID={rep2.conversation_id}, Customer={rep2.customer_name} ({rep2.customer_id}), Score={rep2.overall_score}")

    # Query SQLite database for Customer Call History
    cust_calls = get_evaluations(limit=50, customer_id="CUST-555-9988")
    print(f"\nTotal Calls Found in DB for 'CUST-555-9988': {len(cust_calls)}")
    for idx, c in enumerate(cust_calls):
        print(f"  Call #{idx+1}: ConvID={c['conversation_id']} | Date={c['created_at']} | Score={c['overall_score']} | Order={c['order_id']}")

    assert len(cust_calls) >= 2

    # Query Customer Profiles Summary
    cust_summaries = get_customer_profiles_summary()
    print(f"\nCustomer Profiles Summary Count: {len(cust_summaries)}")
    print("Profiles:", cust_summaries)

    print("\nPASSED: Customer call-by-call tracking verified successfully!")

if __name__ == "__main__":
    asyncio.run(run_tests())
