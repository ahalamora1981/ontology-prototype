import React, { useState } from "react";
import {
  AlertOctagon,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Code2,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import type { ABComparisonSummary, QueryArmResult } from "../types/ontology";
import { ResultChartAndTable } from "./ResultChartAndTable";

interface Props {
  ontologyArm: QueryArmResult;
  bareArm?: QueryArmResult | null;
  abComparison?: ABComparisonSummary | null;
}

export const ABComparePanel: React.FC<Props> = ({
  ontologyArm,
  bareArm,
  abComparison,
}) => {
  const [showBareSql, setShowBareSql] = useState(false);
  const [showOntoSql, setShowOntoSql] = useState(false);

  // Single-arm Ontology-only view when A/B mode is off
  if (!bareArm) {
    return (
      <div className="bg-white border border-[#DFE4EC] rounded-lg overflow-hidden">
        <div className="px-3.5 py-2.5 bg-[#ECFDF5]/60 border-b border-[#D1FAE5] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-[#059669]" />
            <span className="text-[12.5px] font-semibold text-[#065F46]">
              Ontology-Grounded 认证查询结果
            </span>
          </div>
          {ontologyArm.headline_metric_display && (
            <div className="flex items-baseline gap-1.5">
              <span className="text-[11px] text-[#047857]">
                {ontologyArm.headline_metric_label}
              </span>
              <span className="text-[16px] font-bold font-mono-num text-[#065F46]">
                {ontologyArm.headline_metric_display}
              </span>
            </div>
          )}
        </div>
        <div className="p-3.5 space-y-3">
          <p className="text-[12.5px] text-[#334155] leading-relaxed">{ontologyArm.summary}</p>
          {ontologyArm.error ? (
            <div className="text-[12px] text-[#B91C1C] bg-[#FEF2F2] border border-[#FECACA] rounded p-2.5">
              {ontologyArm.error}
            </div>
          ) : (
            <ResultChartAndTable
              columns={ontologyArm.columns}
              rows={ontologyArm.rows}
              chart={ontologyArm.chart}
            />
          )}
          <div>
            <button
              type="button"
              onClick={() => setShowOntoSql((v) => !v)}
              className="inline-flex items-center gap-1 text-[11px] text-[#475569] hover:text-[#1D4ED8] cursor-pointer"
            >
              <Code2 className="w-3.5 h-3.5" />
              {showOntoSql ? "隐藏认证 SQL" : "查看生成 SQL"}
              {showOntoSql ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            </button>
            {showOntoSql && (
              <pre className="mt-1.5 p-2.5 rounded bg-[#F8FAFC] border border-[#E2E8F0] text-[10.5px] font-mono-num text-[#1E293B] overflow-x-auto whitespace-pre-wrap">
                {ontologyArm.sql}
              </pre>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-2.5">
      {/* Executive Verdict Banner */}
      {abComparison && (
        <div className="bg-[#FFFBEB] border border-[#FCD34D] rounded-lg px-3.5 py-2.5 flex flex-col gap-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <AlertOctagon className="w-4 h-4 text-[#D97706] shrink-0" />
              <span className="text-[12.5px] font-semibold text-[#92400E]">
                A/B 口径对比诊断：{abComparison.verdict_badge}
              </span>
            </div>
            {abComparison.deviation_pct !== null && abComparison.deviation_pct !== undefined && (
              <span className="text-[11px] font-mono-num font-semibold px-2 py-0.5 rounded bg-[#FEF3C7] text-[#B45309] border border-[#FDE68A]">
                偏差 {abComparison.deviation_pct > 0 ? "+" : ""}
                {abComparison.deviation_pct}%
              </span>
            )}
          </div>
          <p className="text-[11.5px] text-[#78350F] leading-relaxed">{abComparison.diagnosis}</p>
        </div>
      )}

      {/* Side-by-Side A vs B Cards */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-3">
        {/* Left: Arm A (Bare Schema) */}
        <div className="xl:col-span-5 bg-white border border-[#FECACA] rounded-lg overflow-hidden flex flex-col">
          <div className="px-3 py-2 bg-[#FEF2F2] border-b border-[#FECACA] flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 min-w-0">
              <XCircle className="w-4 h-4 text-[#DC2626] shrink-0" />
              <span className="text-[12px] font-semibold text-[#991B1B] truncate">
                A 组 · 裸库 DDL 直连（无本体）
              </span>
            </div>
            <span className="text-[10px] font-mono-num text-[#B91C1C] shrink-0">
              {(bareArm.latency_ms / 1000).toFixed(1)}s
            </span>
          </div>

          <div className="p-3 space-y-2.5 flex-1 flex flex-col justify-between">
            <div className="space-y-2.5">
              {/* Bare KPI */}
              <div className="bg-[#FFF5F5] border border-[#FEE2E2] rounded-md px-3 py-2 flex items-baseline justify-between gap-2">
                <span className="text-[11px] text-[#991B1B] truncate">
                  {bareArm.headline_metric_label || "裸 SQL 统计值"}
                </span>
                <span className="text-[16px] font-bold font-mono-num text-[#DC2626] line-through decoration-[#DC2626]/60">
                  {bareArm.headline_metric_display || (bareArm.error ? "查询失败" : `${bareArm.row_count} 行`)}
                </span>
              </div>

              {/* Pitfalls detected in Arm A SQL */}
              {abComparison && abComparison.bare_pitfalls.length > 0 && (
                <ul className="space-y-1">
                  {abComparison.bare_pitfalls.map((p, idx) => (
                    <li
                      key={idx}
                      className="text-[11px] text-[#7F1D1D] flex items-start gap-1.5 leading-snug"
                    >
                      <span className="text-[#DC2626] font-bold mt-0.5">✕</span>
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
              )}

              {/* Compact preview table */}
              {bareArm.error ? (
                <div className="text-[11px] text-[#B91C1C] bg-[#FEF2F2] p-2 rounded border border-[#FECACA]">
                  SQL 执行报错：{bareArm.error}
                </div>
              ) : (
                <ResultChartAndTable
                  columns={bareArm.columns}
                  rows={bareArm.rows.slice(0, 5)}
                  chart={null}
                  compact
                />
              )}
            </div>

            <div className="pt-1 border-t border-[#F1F5F9]">
              <button
                type="button"
                onClick={() => setShowBareSql((v) => !v)}
                className="inline-flex items-center gap-1 text-[11px] text-[#991B1B] hover:text-[#DC2626] cursor-pointer"
              >
                <Code2 className="w-3.5 h-3.5" />
                {showBareSql ? "收起 A 组裸 SQL" : "查看 A 组裸 SQL（对比陷阱）"}
                {showBareSql ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              </button>
              {showBareSql && (
                <pre className="mt-1.5 p-2 rounded bg-[#FFF5F5] border border-[#FECACA] text-[10px] font-mono-num text-[#7F1D1D] overflow-x-auto whitespace-pre-wrap">
                  {bareArm.sql}
                </pre>
              )}
            </div>
          </div>
        </div>

        {/* Right: Arm B (Ontology-Grounded) */}
        <div className="xl:col-span-7 bg-white border border-[#A7F3D0] rounded-lg overflow-hidden flex flex-col shadow-2xs">
          <div className="px-3 py-2 bg-[#ECFDF5] border-b border-[#A7F3D0] flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 min-w-0">
              <CheckCircle2 className="w-4 h-4 text-[#059669] shrink-0" />
              <span className="text-[12px] font-semibold text-[#065F46] truncate">
                B 组 · Ontology 本体认证增强（推荐口径）
              </span>
            </div>
            <span className="text-[10px] font-mono-num text-[#047857] shrink-0">
              {(ontologyArm.latency_ms / 1000).toFixed(1)}s
            </span>
          </div>

          <div className="p-3 space-y-2.5 flex-1 flex flex-col justify-between">
            <div className="space-y-2.5">
              {/* Certified KPI */}
              <div className="bg-[#ECFDF5]/60 border border-[#A7F3D0] rounded-md px-3 py-2 flex items-baseline justify-between gap-2">
                <span className="text-[11px] font-medium text-[#065F46] truncate">
                  {ontologyArm.headline_metric_label || "认证指标汇总"}
                </span>
                <span className="text-[18px] font-bold font-mono-num text-[#047857]">
                  {ontologyArm.headline_metric_display || `${ontologyArm.row_count} 行`}
                </span>
              </div>

              {/* Ontology guards */}
              {abComparison && abComparison.ontology_guards.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {abComparison.ontology_guards.map((g, idx) => (
                    <span
                      key={idx}
                      className="inline-flex items-center gap-1 text-[10.5px] text-[#065F46] bg-[#ECFDF5] border border-[#A7F3D0] px-2 py-0.5 rounded"
                    >
                      <ShieldCheck className="w-3 h-3 shrink-0" />
                      {g}
                    </span>
                  ))}
                </div>
              )}

              <p className="text-[12px] text-[#334155] leading-relaxed">{ontologyArm.summary}</p>

              {ontologyArm.error ? (
                <div className="text-[11.5px] text-[#B91C1C] bg-[#FEF2F2] p-2.5 rounded border border-[#FECACA]">
                  {ontologyArm.error}
                </div>
              ) : (
                <ResultChartAndTable
                  columns={ontologyArm.columns}
                  rows={ontologyArm.rows}
                  chart={ontologyArm.chart}
                  compact
                />
              )}
            </div>

            <div className="pt-1 border-t border-[#F1F5F9]">
              <button
                type="button"
                onClick={() => setShowOntoSql((v) => !v)}
                className="inline-flex items-center gap-1 text-[11px] text-[#047857] hover:text-[#065F46] cursor-pointer"
              >
                <Code2 className="w-3.5 h-3.5" />
                {showOntoSql ? "收起 B 组认证 SQL" : "查看 B 组本体认证 SQL"}
                {showOntoSql ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              </button>
              {showOntoSql && (
                <pre className="mt-1.5 p-2 rounded bg-[#F8FAFC] border border-[#A7F3D0] text-[10px] font-mono-num text-[#064E3B] overflow-x-auto whitespace-pre-wrap">
                  {ontologyArm.sql}
                </pre>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
