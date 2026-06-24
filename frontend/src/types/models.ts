export type Locale = "fr" | "ar";

export interface ProjectOut {
  id: string;
  name: string;
  locale: string;
  latest_stage: number | null;
  latest_version: number | null;
}

export interface QuestionOption {
  value: string;
  label: string;
}

export interface NextQuestion {
  id: string;
  dimension: string;
  type: "single_choice" | "multi_choice" | "scale_1_5" | "number" | "bool" | "text";
  text: string;
  help?: string | null;
  options: QuestionOption[];
  answered_count: number;
  total_estimate: number;
}

export interface AnswerAck {
  accepted: boolean;
  coverage: Record<string, number>;
  completeness: number;
  follow_up_hint: string | null;
  done: boolean;
}

export interface Evidence {
  question_id: string;
  fact_key: string;
  value: unknown;
}

export interface DimensionState {
  score: number;
  confidence: number;
  evidence: Evidence[];
  rationale: Record<string, string>;
}

export interface Gap {
  dimension: string;
  declared: number | null;
  computed: number;
  severity: string;
  direction: string;
  explanation: string;
}

export interface Blocker {
  id: string;
  domain: string;
  title: string;
  kind: string;
  rank_score: number;
  explanation: string;
  evidence_facts: string[];
}

export interface StageInfo {
  stage: number;
  name: string;
  confidence: number;
  uncertain: boolean;
  failed_floor: Record<string, unknown> | null;
  provenance: string;
}

export interface ProjectProfile {
  project_id: string;
  locale: string;
  facts: Record<string, unknown>;
  dimensions: Record<string, DimensionState>;
  self_declared_stage: number | null;
  classified_stage: number | null;
  completeness: number;
  uncertain: boolean;
  version: number;
}

export interface DynamicInsight {
  question: string;
  answer: string;
  rationale: string | null;
  dimension: string;
}

export interface CriterionContribution {
  key: string;
  label: string;
  value: number;
  weight: number;
  contribution: number;
  present: boolean;
  evidence_facts: string[];
}

export interface SubScore {
  key: string;
  label: string;
  value: number;
  weight: number;
  confidence: number;
  fundamental: boolean;
  criteria: CriterionContribution[];
  improvement: string | null;
}

export interface CompositeScore {
  key: string;
  label: string;
  value: number;
  level: "weak" | "moderate" | "strong";
  confidence: number;
  fundamental: boolean;
  subscores: SubScore[];
  justification: string;
  improvement: { subscore: string; action: string } | null;
  delta: number | null;
}

export interface Anomaly {
  id: string;
  severity: string;
  message: string;
}

export interface ScoreBoard {
  composites: CompositeScore[];
  overall: number;
  overall_level: string;
  overall_delta: number | null;
  anomalies: Anomaly[];
}

export interface DiagnosticResult {
  session_id: string;
  project_id: string;
  classification: StageInfo;
  self_declared_stage: number | null;
  profile: ProjectProfile;
  gaps: Gap[];
  blockers: Blocker[];
  synthesis: string | null;
  dynamic_insights: DynamicInsight[];
  scores: ScoreBoard | null;
  previous_stage: number | null;
  roadmap: unknown | null;
}

export interface ReplayResponse {
  before: DiagnosticResult;
  after: DiagnosticResult;
  changed_fields: string[];
}

// --- Feature 3: grounded roadmap + knowledge base ---

export interface ResourceRef {
  id: string;
  name: string;
  type: string;
  provider: string;
  description: string;
  url: string | null;
  target_stages: number[];
  target_dimensions: string[];
  addresses_blockers: string[];
  sectors: string[];
  eligibility: string | null;
  language: string[];
  relevance: number;
  confidence: number;
  reasons: string[];
}

export interface RoadmapStep {
  id: string;
  phase: "immediate" | "short_term" | "growth";
  priority: number;
  dimension: string | null;
  origin: "blocker" | "stage_floor" | "score_improvement";
  origin_ref: string | null;
  title: string;
  why: string;
  confidence: number;
  resources: ResourceRef[];
}

export interface Roadmap {
  session_id: string | null;
  project_id: string | null;
  stage: number;
  next_stage: number | null;
  locale: string;
  confidence: number;
  uncertain: boolean;
  uncertainty_note: string | null;
  generated_with_llm: boolean;
  narrative: string | null;
  steps: RoadmapStep[];
  document_signals: string[];
  kb_size: number;
}

export interface ProjectDocument {
  id: string;
  filename: string;
  content_type: string | null;
  char_count: number;
  signals: string[];
  extracted_with_llm: boolean;
}

// --- Feature 4: AI co-pilot assistant ---

export interface AppliedUpdate {
  fact: string;
  value: unknown;
  note?: string | null;
}

export interface AssistantSummary {
  stage: number;
  stage_name: string;
  confidence: number;
  overall: number;
  overall_delta: number | null;
  composite_deltas: { key: string; label: string; value: number; delta: number | null }[];
}

export interface AssistantResponse {
  session_id: string;
  reply: string;
  intent: string;
  provider: string | null;
  applied_updates: AppliedUpdate[];
  rejected_updates: { fact: string; value: unknown; reason: string }[];
  logged_actions: string[];
  updated: boolean;
  stage_changed: boolean;
  summary: AssistantSummary;
}

export interface AssistantHistoryMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  meta: Record<string, unknown>;
  created_at: string;
}
