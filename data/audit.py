import os
import sys
import json
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, '.')

from backend.pipeline.stt import WhisperTranscriber
from backend.pipeline.diarization import PyannoteDiarizer
from backend.pipeline.merge import align_stt_and_diarization, assign_roles, parse_text_transcript
from backend.pipeline.sentiment import SentimentAnalyzer
from backend.pipeline.ner import EntityExtractor
from backend.pipeline.topics import TopicExtractor
from backend.pipeline.embeddings import EmbeddingAnalyzer
from backend.pipeline.consistency import ConsistencyChecker
from backend.pipeline.llm_judge import LLMJudge
from backend.pipeline.aggregator import aggregate_evaluation_report

print('====================================================')
print('AUDIT 1: Pyannote Model & HF_TOKEN Status')
print('====================================================')
hf_token = os.getenv('HF_TOKEN')
print(f'HF_TOKEN in .env: {repr(hf_token)}')

diarizer = PyannoteDiarizer()
diar_result = diarizer.diarize('data/sample_call.wav')
print(f'Diarization Result ({len(diar_result)} segments):', diar_result)

print('\n====================================================')
print('AUDIT 2: Groq API Key & Live Call Status')
print('====================================================')
groq_key = os.getenv('GROQ_API_KEY')
print(f'GROQ_API_KEY in .env: {repr(groq_key)}')

judge = LLMJudge()
sample_turns = [
    {'turn_index': 0, 'speaker_id': 'SPEAKER_00', 'role': 'agent', 'text': 'Thank you for calling SwiftCare Support, my name is Alex. How can I help?'},
    {'turn_index': 1, 'speaker_id': 'SPEAKER_01', 'role': 'customer', 'text': 'Hi, I placed an order ORD-98765 three days ago and need an update.'}
]
sample_nlp = {
    'sentiment': {'delta': 0.5, 'start_score': 0.0, 'end_score': 0.5},
    'topics': {'customer_topics': ['order', 'ord 98765']},
    'embeddings': {'flagged_repetitions': []},
    'consistency': {'flagged_contradictions': []}
}

print('Calling judge.evaluate_conversation()...')
judge_output = judge.evaluate_conversation(sample_turns, sample_nlp)
print('RAW JUDGE OUTPUT OBJECT:')
print(json.dumps(judge_output, indent=2))

print('\n====================================================')
print('AUDIT 3: Role Assignment Verification')
print('====================================================')
known_text = '''Agent: Thank you for calling SwiftCare Support, my name is Alex. How can I assist you with your order today?
Customer: Hi Alex, I placed an order three days ago for a wireless headset, order number ORD-98765.'''

role_tagged = parse_text_transcript(known_text)
print('Role Tagged Output:')
for t in role_tagged:
    print(f'  Turn #{t["turn_index"]}: Speaker={t["speaker_id"]} -> Role={t["role"]} | Text="{t["text"][:50]}..."')

print('\n====================================================')
print('AUDIT 4: Weighted Score Aggregator Math Verification')
print('====================================================')
report = aggregate_evaluation_report('audit_conv_001', sample_turns, sample_nlp, judge_output)
m = report.metric_scores

print('10 Metric Breakdown:')
print(f'  1. Intent Recognition (10%):       {m.intent_recognition}')
print(f'  2. Concern Coverage (12%):         {m.concern_coverage}')
print(f'  3. Resolution Quality (18%):       {m.resolution_quality}')
print(f'  4. Communication Quality (12%):    {m.communication_quality}')
print(f'  5. Response Relevance (10%):       {m.response_relevance}')
print(f'  6. Flow & Coherence (8%):          {m.flow_coherence}')
print(f'  7. Sentiment Trajectory (10%):     {m.sentiment_trajectory}')
print(f'  8. Repetition Penalty (8%):        {m.repetition_penalty}')
print(f'  9. Correctness & Consistency (8%): {m.correctness_consistency}')
print(f' 10. Semantic Alignment (4%):        {m.semantic_alignment}')

manual_math = (
    m.intent_recognition * 0.10 +
    m.concern_coverage * 0.12 +
    m.resolution_quality * 0.18 +
    m.communication_quality * 0.12 +
    m.response_relevance * 0.10 +
    m.flow_coherence * 0.08 +
    m.sentiment_trajectory * 0.10 +
    m.repetition_penalty * 0.08 +
    m.correctness_consistency * 0.08 +
    m.semantic_alignment * 0.04
)
print(f'Manual Sum: {manual_math:.4f}')
print(f'Report overall_score: {report.overall_score}')
print(f'Math Match Check: {int(round(manual_math)) == report.overall_score}')
