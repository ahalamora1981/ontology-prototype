import React from "react";
import {
  AlertTriangle,
  ArrowRight,
  Cpu,
  GitBranch,
  Loader2,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import type { RootCauseResponse } from "../types/ontology";
import { ActionSimulatorCard } from "./ActionSimulatorCard";

interface Props {
  open: boolean;
  loading: boolean;
  data: RootCauseResponse | null;
  error: string | null;
  onClose: () => void;
}

export const RootCauseDrawer: React.FC<Props> = ({
  open,
  loading,
  data,
  error,
  onClose,
}) => {
  if (!open) return null;

  const target = data?.target || {};
  const jev = data?.jev_decision;
  const urgencyPct = jev ? Math.min(100, Math.round((jev.urgency_score / 3.0) * 100)) : 0;

  return (
    <aside className="w-[460px] shrink-0 h-full bg-white border-l border-[#DFE4EC] flex flex-col shadow-lg z-10">
      {/* Header */}
      <div className="px-4 py-3 bg-[#FFF5F5] border-b border-[#FECACA] flex items-center justify-between gap-2 shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-7 h-7 rounded-md bg-[#DC2626] text-white flex items-center justify-center shrink-0">
            <GitBranch className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <h3 className="text-[13px] font-semibold text-[#7F1D1D] truncate">
              本体图谱多跳根因溯源 &amp; Action 推演
            </h3>
            <p className="text-[10.5px] text-[#B91C1C] truncate">
              已同步点亮左侧「销 → 运 → 产」因果关系路径
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="p-1 text-[#991B1B] hover:bg-[#FEE2E2] rounded cursor-pointer"
          title="关闭溯源抽屉"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {loading && (
          <div className="py-12 flex flex-col items-center justify-center gap-2 text-[#475569]">
            <Loader2 className="w-6 h-6 animate-spin text-[#1D4ED8]" />
            <span className="text-[12px]">正在沿本体关系多跳查询 DuckDB 并调用 Jev 1.16 评估风险…</span>
          </div>
        )}

        {error && (
          <div className="text-[12px] text-[#B91C1C] bg-[#FEF2F2] border border-[#FECACA] rounded-md p-3">
            根因下钻失败：{error}
          </div>
        )}

        {!loading && data && (
          <>
            {/* Target Anomaly Summary Card */}
            <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3 space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-[10px] font-semibold uppercase tracking-wide text-[#DC2626] bg-[#FEF2F2] border border-[#FECACA] px-1.5 py-0.5 rounded">
                    异常告警锚点
                  </span>
                  <h4 className="text-[13.5px] font-bold text-[#0F172A] mt-1">
                    {String(target.product_name || target.product_id || "核心告警对象")}
                  </h4>
                  <p className="text-[11px] text-[#64748B]">
                    节点：{String(target.location_name || "—")}
                    {target.product_id ? ` · 编码 ${String(target.product_id)}` : ""}
                  </p>
                </div>
                {target.cover_days !== undefined && (
                  <div className="text-right shrink-0">
                    <div className="text-[18px] font-bold font-mono-num text-[#DC2626]">
                      {Number(target.cover_days).toFixed(1)} 天
                    </div>
                    <div className="text-[10px] text-[#991B1B]">可用覆盖（红线 10天）</div>
                  </div>
                )}
              </div>

              {target.qty_on_hand !== undefined && (
                <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#E2E8F0] text-center">
                  <div className="bg-white rounded border border-[#E2E8F0] py-1.5 px-2">
                    <div className="text-[10px] text-[#64748B]">名义在库</div>
                    <div className="text-[13px] font-bold font-mono-num text-[#475569]">
                      {String(target.qty_on_hand)}
                    </div>
                  </div>
                  <div className="bg-[#FEF2F2] rounded border border-[#FECACA] py-1.5 px-2">
                    <div className="text-[10px] text-[#B91C1C]">GSP 冻结锁定</div>
                    <div className="text-[13px] font-bold font-mono-num text-[#DC2626]">
                      {String(target.qty_locked)}
                    </div>
                  </div>
                  <div className="bg-[#FFFBEB] rounded border border-[#FDE68A] py-1.5 px-2">
                    <div className="text-[10px] text-[#B45309]">有效可售</div>
                    <div className="text-[13px] font-bold font-mono-num text-[#D97706]">
                      {String(target.qty_available)}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Jev 1.16 System 1 Risk Assessment Bar */}
            {jev && (
              <div className="bg-[#EEF2FF]/60 border border-[#C7D2FE] rounded-lg p-3 space-y-2">
                <div className="flex items-center justify-between text-[11.5px]">
                  <span className="font-semibold text-[#312E81] flex items-center gap-1.5">
                    <Cpu className="w-3.5 h-3.5 text-[#4F46E5]" />
                    Jev 1.16 实时证据风险定级
                  </span>
                  <span className="font-mono-num text-[10.5px] text-[#4F46E5]">
                    {jev.latency_ms}ms · 立即干预概率 {Math.round(jev.needs_immediate_action_prob * 100)}%
                  </span>
                </div>
                <div className="flex items-center gap-2.5">
                  <div className="flex-1 h-2 bg-white rounded-full overflow-hidden border border-[#C7D2FE]">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#F59E0B] to-[#DC2626]"
                      style={{ width: `${urgencyPct}%` }}
                    />
                  </div>
                  <span className="text-[12px] font-bold font-mono-num text-[#B91C1C]">
                    {jev.urgency_score.toFixed(2)} / 3.00
                  </span>
                </div>
              </div>
            )}

            {/* Multi-Hop Causal Branches */}
            <div className="space-y-2.5">
              <div className="text-[11.5px] font-semibold text-[#334155] flex items-center justify-between">
                <span>沿本体拓扑穿透的实时证据链（{data.branches.length} 条）</span>
                <span className="text-[10px] font-mono-num text-[#64748B]">DuckDB Live SQL</span>
              </div>

              {data.branches.map((br) => {
                const isCrit = br.severity === "CRITICAL";
                const isOpp = br.severity === "OPPORTUNITY";
                const badgeCls = isCrit
                  ? "bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]"
                  : isOpp
                    ? "bg-[#ECFDF5] text-[#047857] border-[#A7F3D0]"
                    : "bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]";
                const borderCls = isCrit
                  ? "border-l-[#DC2626]"
                  : isOpp
                    ? "border-l-[#059669]"
                    : "border-l-[#D97706]";

                return (
                  <div
                    key={br.id}
                    className={`bg-white border border-[#E2E8F0] border-l-4 ${borderCls} rounded-md p-3 space-y-2`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className={`text-[10px] font-semibold px-1.5 py-0.5 rounded border ${badgeCls}`}>
                        {br.stage}
                      </span>
                      <span className="text-[10px] text-[#64748B] flex items-center gap-1">
                        {isCrit ? (
                          <ShieldAlert className="w-3 h-3 text-[#DC2626]" />
                        ) : isOpp ? (
                          <Sparkles className="w-3 h-3 text-[#059669]" />
                        ) : (
                          <AlertTriangle className="w-3 h-3 text-[#D97706]" />
                        )}
                        {br.severity}
                      </span>
                    </div>

                    <h5 className="text-[12.5px] font-semibold text-[#0F172A] leading-snug">
                      {br.title}
                    </h5>

                    <div className="space-y-1.5 pl-1 border-l border-dashed border-[#CBD5E1] ml-1">
                      {br.hops.map((hop, idx) => (
                        <div key={idx} className="flex items-start gap-1.5 text-[11px] pl-2">
                          <ArrowRight className="w-3 h-3 text-[#94A3B8] shrink-0 mt-0.5" />
                          <span className="text-[#334155] leading-snug">
                            <span className="font-mono-num text-[10px] text-[#475569] bg-[#F1F5F9] px-1 py-0.2 rounded mr-1">
                              {hop.entity}
                            </span>
                            {hop.label}
                          </span>
                        </div>
                      ))}
                    </div>

                    <p className="text-[11px] text-[#64748B] bg-[#F8FAFC] rounded px-2 py-1.5 leading-snug">
                      {br.impact_text}
                    </p>
                  </div>
                );
              })}
            </div>

            {/* Interactive Action Simulator */}
            <ActionSimulatorCard
              domainId={data.domain_id}
              actions={data.actions}
              recommendedActionId={jev?.recommended_action_id}
              recommendedConfidence={jev?.action_confidence}
            />
          </>
        )}
      </div>
    </aside>
  );
};
