export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export interface EvaluationReport {
  conversation_id: string;
  customer_id?: string;
  customer_name?: string;
  customer_phone?: string;
  agent_name?: string;
  order_id?: string;
  overall_score: number;
  resolution_status: string;
  resolution_confidence: number;
  metric_scores: Record<string, number>;
  flagged_issues: Array<{ type: string; turn: number; text: string; description?: string }>;
  redaction_log: Array<{ entity_type: string; masked_pattern: string; turn_index?: number }>;
  judge_agreement?: Record<string, any>;
  stt_stats?: {
    model_name?: string;
    accuracy_score?: number;
    diarization_confidence?: number;
    rtf_latency?: number;
  };
  top_topics_tfidf: string[];
  strengths: string[];
  weaknesses: string[];
  recommended_improvements: string[];
  final_verdict: string;
  transcript?: Array<{ turn_index: number; role: "agent" | "customer"; text: string }>;
  created_at?: string;
}

export interface RAGResponse {
  answer: string;
  retrieved_calls: Array<{
    conversation_id: string;
    customer_id?: string;
    customer_name?: string;
    agent_name?: string;
    overall_score: number;
    resolution_status: string;
    final_verdict: string;
  }>;
}

export interface RubricConfig {
  rubric_id: string;
  name: string;
  description: string;
  metrics: Array<{
    id: string;
    name: string;
    weight: number;
    prompt_instruction: string;
    is_custom?: boolean;
  }>;
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE_URL}/health`);
  return res.json();
}

export async function evaluateCall(formData: FormData): Promise<EvaluationReport> {
  const res = await fetch(`${API_BASE_URL}/evaluate`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err);
  }
  return res.json();
}

export async function queryRAG(query: string, topK: number = 4): Promise<RAGResponse> {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: topK }),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err);
  }
  return res.json();
}

export async function fetchCustomerHistory(customerId?: string, search?: string): Promise<EvaluationReport[]> {
  const params = new URLSearchParams();
  if (customerId) params.append("customer_id", customerId);
  if (search) params.append("search", search);

  const queryString = params.toString() ? `?${params.toString()}` : "";
  const res = await fetch(`${API_BASE_URL}/history${queryString}`);
  if (!res.ok) return [];
  return res.json();
}

export async function fetchRubrics(): Promise<RubricConfig[]> {
  const res = await fetch(`${API_BASE_URL}/rubrics`);
  if (!res.ok) return [];
  return res.json();
}

export async function saveRubric(rubric: RubricConfig): Promise<any> {
  const res = await fetch(`${API_BASE_URL}/rubrics`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(rubric),
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err);
  }
  return res.json();
}
