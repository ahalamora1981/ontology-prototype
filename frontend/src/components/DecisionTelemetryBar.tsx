import React from "react";
import { AlertTriangle, CheckCircle2, Cpu, ShieldAlert, Sparkles } from "lucide-react";
import type { DecisionTelemetry, RetrievedConcept } from "../types/ontology";

const ROUTE_LABELS: Record<string, string> = {
  bi_metric_query: "指标问数分析",
  root_cause_action: "根因下钻 + 决策推演",
  definition_lookup: "本体口径查询",
  out_of_scope_refusal: "超范围诚实拒答",
};

interface Props {
  telemetry: DecisionTelemetry;
  retrieved: RetrievedConcept[];
  totalLatencyMs: number;
}

export const DecisionTelemetryBar: React.FC<Props> = ({
  telemetry,
  retrieved,
  totalLatencyMs,
}) => {
  const inScopePct = Math.round(telemetry.in_scope_prob * 100);
  const trapPct = Math.round(telemetry.trap_risk_prob * 100);
  const isRefused = telemetry.in_scope_prob < 0.35 || telemetry.intent_route === "out_of_scope_refusal";

  return (
    <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg px-3 py-2 flex flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2 text-[11px]">
          <span className="inline-flex items-center gap-1 font-semibold text-[#312E81] bg-[#EEF2FF] border border-[#C7D2FE] px-2 py-0.5 rounded">
            <Cpu className="w-3 h-3" />
            System 1 · Jev 1.16
            <span className="font-mono-num text-[#4F46E5] ml-0.5">{telemetry.latency_ms}ms</span>
          </span>

          {isRefused ? (
            <span className="inline-flex items-center gap-1 font-medium text-[#B91C1C] bg-[#FEF2F2] border border-[#FECACA] px-2 py-0.5 rounded font-mono-num">
              <ShieldAlert className="w-3 h-3" />
              本体覆盖 {inScopePct}% · 已拦截防幻觉
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 font-medium text-[#047857] bg-[#ECFDF5] border border-[#A7F3D0] px-2 py-0.5 rounded font-mono-num">
              <CheckCircle2 className="w-3 h-3" />
              本体覆盖 {inScopePct}%
            </span>
          )}

          <span className="inline-flex items-center gap-1 font-medium text-[#1E3A8A] bg-[#EFF6FF] border border-[#BFDBFE] px-2 py-0.5 rounded">
            路由：{ROUTE_LABELS[telemetry.intent_route] || telemetry.intent_route}
            <span className="font-mono-num text-[#2563EB]">
              ({Math.round(telemetry.intent_confidence * 100)}%)
            </span>
          </span>

          {!isRefused && trapPct >= 55 && (
            <span className="inline-flex items-center gap-1 font-medium text-[#B45309] bg-[#FFFBEB] border border-[#FDE68A] px-2 py-0.5 rounded">
              <AlertTriangle className="w-3 h-3" />
              口径陷阱预警 <span className="font-mono-num">{trapPct}%</span>
            </span>
          )}
        </div>

        <span className="text-[11px] font-mono-num text-[#64748B]">
          端到端 {(totalLatencyMs / 1000).toFixed(1)}s
        </span>
      </div>

      {retrieved.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-[#E2E8F0]/80">
          <span className="inline-flex items-center gap-1 text-[10px] font-medium text-[#64748B]">
            <Sparkles className="w-3 h-3 text-[#4F46E5]" />
            Qwen3-Emb 召回:
          </span>
          {retrieved.slice(0, 5).map((c) => (
            <span
              key={`${c.kind}-${c.id}`}
              className={`inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded border ${
                c.kind === "metric"
                  ? "bg-[#ECFDF5] border-[#A7F3D0] text-[#065F46]"
                  : c.kind === "rule"
                    ? "bg-[#FFFBEB] border-[#FDE68A] text-[#92400E]"
                    : c.kind === "action"
                      ? "bg-[#EEF2FF] border-[#C7D2FE] text-[#3730A3]"
                      : "bg-white border-[#CBD5E1] text-[#334155]"
              }`}
            >
              <span className="font-medium">{c.label}</span>
              <span className="font-mono-num opacity-75">{c.score.toFixed(2)}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
};
