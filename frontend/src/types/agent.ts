export type Goal = "Sales" | "Investor" | "Recruiting" | "Ad Campaign";

export interface Metrics { provider: string; model: string; calls: number; input_tokens: number; output_tokens: number }

export interface AgentEvent {
  step: number;
  name: string;
  metrics: Metrics;
  data: { logo?: string | null; favicon?: string | null; colors?: string[]; fonts?: string[]; run_id?: number; warnings?: string[]; fact_check?: { supported: boolean; unsupported_claims: string[] } } | null;
}
