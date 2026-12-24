export interface DomainSummary {
  id: string;
  name: string;
  short_name: string;
  version: string;
  industry: string;
  description: string;
  reference_date: string;
  entity_count: number;
  relation_count: number;
  metric_count: number;
  rule_count: number;
  action_count: number;
  total_rows: number;
}

export interface StageDef {
  id: string;
  label: string;
  color: string;
}

export interface EntityAttribute {
  name: string;
  label: string;
  type?: string;
}

export interface OntologyEntity {
  id: string;
  label: string;
  en_label?: string;
  stage: string;
  physical_table: string;
  primary_key: string;
  position: { x: number; y: number };
  description: string;
  synonyms: string[];
  key_attributes: EntityAttribute[];
  row_count: number;
}

export interface OntologyRelation {
  id: string;
  from: string;
  to: string;
  label: string;
  join_sql: string;
  cardinality: string;
}

export interface OntologyMetric {
  id: string;
  label: string;
  certified: boolean;
  owner: string;
  unit?: string;
  synonyms: string[];
  related_entities: string[];
  formula_human: string;
  sql_snippet: string;
  trap_warning?: string;
}

export interface OntologyRule {
  id: string;
  label: string;
  certified: boolean;
  related_entities: string[];
  condition_human: string;
  trap_category?: string;
}

export interface ActionParamOption {
  value: string;
  label: string;
}

export interface ActionParam {
  name: string;
  label: string;
  type: "slider" | "select" | "integer";
  min?: number;
  max?: number;
  step?: number;
  default: string | number;
  options?: ActionParamOption[];
}

export interface OntologyAction {
  id: string;
  label: string;
  category: string;
  icon?: string;
  description: string;
  parameters: ActionParam[];
}

export interface DemoQuestion {
  id: string;
  tag: string;
  tag_type: "ab" | "rule" | "root_cause" | "compliance" | "refusal";
  question: string;
  hint: string;
  recommended_ab: boolean;
}

export interface FullOntologyResponse {
  domain: DomainSummary;
  stages: StageDef[];
  entities: OntologyEntity[];
  relations: OntologyRelation[];
  metrics: OntologyMetric[];
  rules: OntologyRule[];
  actions: OntologyAction[];
  demo_questions: DemoQuestion[];
  table_counts: Record<string, number>;
}

export interface RetrievedConcept {
  kind: "entity" | "metric" | "rule" | "action";
  id: string;
  label: string;
  score: number;
  detail: string;
}

export interface DecisionTelemetry {
  model: string;
  latency_ms: number;
  in_scope_prob: number;
  intent_route: string;
  intent_confidence: number;
  intent_probabilities: Record<string, number>;
  trap_risk_prob: number;
  trap_category?: string | null;
  urgency_score?: number | null;
  urgency_label?: string | null;
}

export interface ChartSpec {
  type: "bar" | "line" | "horizontal_bar" | "table";
  title: string;
  x_key?: string | null;
  y_keys: string[];
  y_labels: Record<string, string>;
  unit?: string | null;
}

export interface QueryArmResult {
  mode: "bare_schema" | "ontology_grounded";
  sql: string;
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;
  headline_metric_label?: string | null;
  headline_metric_value?: number | null;
  headline_metric_display?: string | null;
  summary: string;
  chart?: ChartSpec | null;
  error?: string | null;
  latency_ms: number;
  repaired: boolean;
}

export interface ABComparisonSummary {
  bare_value?: number | null;
  ontology_value?: number | null;
  deviation_pct?: number | null;
  verdict_badge: string;
  diagnosis: string;
  bare_pitfalls: string[];
  ontology_guards: string[];
}

export interface HighlightSubgraph {
  entity_ids: string[];
  relation_ids: string[];
  metric_ids: string[];
  rule_ids: string[];
  mode: "normal" | "root_cause";
}

export interface DrilldownHint {
  available: boolean;
  label: string;
  entity_type: string;
  entity_id: string;
  location_id?: string | null;
  reason: string;
}

export interface AskResponse {
  domain_id: string;
  question: string;
  session_id: string;
  status: "answered" | "refused";
  telemetry: DecisionTelemetry;
  retrieved_concepts: RetrievedConcept[];
  highlight: HighlightSubgraph;
  ontology_arm?: QueryArmResult | null;
  bare_arm?: QueryArmResult | null;
  ab_comparison?: ABComparisonSummary | null;
  refusal_reason?: string | null;
  alternative_suggestions: {
    metric_label: string;
    description: string;
    suggested_question: string;
  }[];
  drilldown?: DrilldownHint | null;
  total_latency_ms: number;
}

export interface RootCauseBranch {
  id: string;
  stage: string;
  severity: "CRITICAL" | "HIGH" | "OPPORTUNITY";
  title: string;
  path: string[];
  hops: { entity: string; code: string; label: string }[];
  impact_text: string;
}

export interface RootCauseResponse {
  domain_id: string;
  target: Record<string, unknown>;
  branches: RootCauseBranch[];
  surplus_candidates?: Record<string, unknown>[];
  jev_decision: {
    model: string;
    latency_ms: number;
    urgency_score: number;
    urgency_confidence: number;
    needs_immediate_action_prob: number;
    recommended_action_id?: string | null;
    action_confidence: number;
    action_probabilities: Record<string, number>;
  };
  actions: OntologyAction[];
  highlight: HighlightSubgraph;
  latency_ms: number;
}

export interface ActionSimulationResponse {
  domain_id: string;
  action_id: string;
  params: Record<string, unknown>;
  kpis: {
    label: string;
    before: string;
    after: string;
    delta: string;
    positive: boolean;
  }[];
  summary: string;
  receipt?: {
    order_no: string;
    domain_id: string;
    action_id: string;
    status: string;
    created_at: string;
    summary: string;
  } | null;
  recent_dispatches: {
    order_no: string;
    action_id: string;
    status: string;
    created_at: string;
    summary: string;
  }[];
}

export interface HealthResponse {
  status: string;
  models: {
    llm: { model: string; configured: boolean };
    decision: { model: string; configured: boolean };
    embedding: { model: string; dimensions: number; configured: boolean };
  };
  domains: string[];
}
