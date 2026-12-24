"""Pydantic schemas for Ontology Prototype REST APIs."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    ab_mode: bool = True
    session_id: str | None = None


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    top_k: int = Field(default=6, ge=1, le=20)


class RootCauseRequest(BaseModel):
    entity_type: str = "DrugProduct"
    entity_id: str = "MAB-001"
    location_id: str | None = "LOC-CDC-EC"
    context_summary: str | None = None


class ActionSimulateRequest(BaseModel):
    action_id: str
    params: dict[str, Any] = Field(default_factory=dict)
    commit_mock: bool = False


class RetrievedConcept(BaseModel):
    kind: Literal["entity", "metric", "rule", "action"]
    id: str
    label: str
    score: float
    detail: str


class DecisionTelemetry(BaseModel):
    model: str
    latency_ms: int
    in_scope_prob: float
    intent_route: str
    intent_confidence: float
    intent_probabilities: dict[str, float] = Field(default_factory=dict)
    trap_risk_prob: float
    trap_category: str | None = None
    urgency_score: float | None = None
    urgency_label: str | None = None


class ChartSpec(BaseModel):
    type: Literal["bar", "line", "horizontal_bar", "table"] = "bar"
    title: str = ""
    x_key: str | None = None
    y_keys: list[str] = Field(default_factory=list)
    y_labels: dict[str, str] = Field(default_factory=dict)
    unit: str | None = None


class QueryArmResult(BaseModel):
    mode: Literal["bare_schema", "ontology_grounded"]
    sql: str
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    row_count: int = 0
    headline_metric_label: str | None = None
    headline_metric_value: float | None = None
    headline_metric_display: str | None = None
    summary: str = ""
    chart: ChartSpec | None = None
    error: str | None = None
    latency_ms: int = 0
    repaired: bool = False


class ABComparisonSummary(BaseModel):
    bare_value: float | None = None
    ontology_value: float | None = None
    deviation_pct: float | None = None
    verdict_badge: str
    diagnosis: str
    bare_pitfalls: list[str] = Field(default_factory=list)
    ontology_guards: list[str] = Field(default_factory=list)


class HighlightSubgraph(BaseModel):
    entity_ids: list[str] = Field(default_factory=list)
    relation_ids: list[str] = Field(default_factory=list)
    metric_ids: list[str] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)
    mode: Literal["normal", "root_cause"] = "normal"


class DrilldownHint(BaseModel):
    available: bool = False
    label: str = "沿本体图谱根因下钻"
    entity_type: str = "DrugProduct"
    entity_id: str = "MAB-001"
    location_id: str | None = "LOC-CDC-EC"
    reason: str = ""


class AskResponse(BaseModel):
    domain_id: str
    question: str
    session_id: str
    status: Literal["answered", "refused"]
    telemetry: DecisionTelemetry
    retrieved_concepts: list[RetrievedConcept] = Field(default_factory=list)
    highlight: HighlightSubgraph
    ontology_arm: QueryArmResult | None = None
    bare_arm: QueryArmResult | None = None
    ab_comparison: ABComparisonSummary | None = None
    refusal_reason: str | None = None
    alternative_suggestions: list[dict[str, str]] = Field(default_factory=list)
    drilldown: DrilldownHint | None = None
    total_latency_ms: int = 0
