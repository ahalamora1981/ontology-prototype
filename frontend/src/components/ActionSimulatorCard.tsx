import React, { useEffect, useState } from "react";
import { CheckCircle2, Play, Send, SlidersHorizontal, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { ActionSimulationResponse, OntologyAction } from "../types/ontology";

interface Props {
  domainId: string;
  actions: OntologyAction[];
  recommendedActionId?: string | null;
  recommendedConfidence?: number;
}

export const ActionSimulatorCard: React.FC<Props> = ({
  domainId,
  actions,
  recommendedActionId,
  recommendedConfidence,
}) => {
  const initialAction =
    actions.find((a) => a.id === recommendedActionId) || actions[0] || null;
  const [activeActionId, setActiveActionId] = useState<string>(initialAction?.id || "");
  const [params, setParams] = useState<Record<string, string | number>>({});
  const [simResult, setSimResult] = useState<ActionSimulationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [dispatching, setDispatching] = useState(false);

  const activeAction = actions.find((a) => a.id === activeActionId) || actions[0];

  // Reset default params when switching action or domain
  useEffect(() => {
    if (!activeAction) return;
    const defaults: Record<string, string | number> = {};
    for (const p of activeAction.parameters) {
      defaults[p.name] = p.default;
    }
    setParams(defaults);
  }, [activeAction?.id, domainId]);

  // Run live simulation whenever params change
  useEffect(() => {
    if (!activeAction || Object.keys(params).length === 0) return;
    let cancelled = false;
    setLoading(true);
    api
      .simulateAction(domainId, activeAction.id, params, false)
      .then((res) => {
        if (!cancelled) setSimResult(res);
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [domainId, activeAction?.id, JSON.stringify(params)]);

  const handleDispatchMock = async () => {
    if (!activeAction) return;
    setDispatching(true);
    try {
      const res = await api.simulateAction(domainId, activeAction.id, params, true);
      setSimResult(res);
    } finally {
      setDispatching(false);
    }
  };

  if (!activeAction) return null;

  return (
    <div className="bg-white border border-[#CBD5E1] rounded-lg overflow-hidden shadow-2xs">
      <div className="px-3.5 py-2.5 bg-[#EFF6FF] border-b border-[#BFDBFE] flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <SlidersHorizontal className="w-4 h-4 text-[#1D4ED8]" />
          <span className="text-[12.5px] font-semibold text-[#1E3A8A]">
            Ontology Action 推演与模拟下发
          </span>
        </div>
        {recommendedConfidence !== undefined && (
          <span className="text-[10px] font-mono-num bg-white text-[#4F46E5] border border-[#C7D2FE] px-1.5 py-0.5 rounded flex items-center gap-1">
            <Sparkles className="w-3 h-3" />
            Jev 优选置信度 {Math.round(recommendedConfidence * 100)}%
          </span>
        )}
      </div>

      {/* Action Selector Tabs */}
      {actions.length > 1 && (
        <div className="px-3 pt-2.5 flex gap-1.5 border-b border-[#F1F5F9] pb-2">
          {actions.map((act) => {
            const isActive = act.id === activeAction.id;
            const isRec = act.id === recommendedActionId;
            return (
              <button
                key={act.id}
                type="button"
                onClick={() => setActiveActionId(act.id)}
                className={`flex-1 text-left px-2.5 py-1.5 rounded-md border text-[11px] transition-all cursor-pointer ${
                  isActive
                    ? "bg-[#EFF6FF] border-[#93C5FD] text-[#1D4ED8] font-semibold"
                    : "bg-[#F8FAFC] border-[#E2E8F0] text-[#475569] hover:bg-white"
                }`}
              >
                <div className="flex items-start justify-between gap-1.5">
                  <span className="leading-snug">{act.label}</span>
                  {isRec && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-[#4F46E5] text-white shrink-0">
                      推荐
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      )}

      <div className="p-3.5 space-y-3">
        <p className="text-[11.5px] text-[#475569] leading-relaxed">{activeAction.description}</p>

        {/* Interactive Parameters */}
        <div className="space-y-2.5 bg-[#F8FAFC] border border-[#E2E8F0] rounded-md p-2.5">
          {activeAction.parameters.map((p) => {
            const val = params[p.name] ?? p.default;
            if (p.type === "slider") {
              return (
                <div key={p.name} className="space-y-1">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-medium text-[#334155]">{p.label}</span>
                    <span className="font-mono-num font-bold text-[#1D4ED8] bg-white px-2 py-0.5 rounded border border-[#BFDBFE]">
                      {val}
                    </span>
                  </div>
                  <input
                    type="range"
                    min={p.min ?? 0}
                    max={p.max ?? 100}
                    step={p.step ?? 1}
                    value={Number(val)}
                    onChange={(e) =>
                      setParams((prev) => ({ ...prev, [p.name]: Number(e.target.value) }))
                    }
                    className="w-full accent-[#1D4ED8] cursor-pointer"
                  />
                  <div className="flex justify-between text-[9.5px] font-mono-num text-[#94A3B8]">
                    <span>{p.min}</span>
                    <span>{p.max}</span>
                  </div>
                </div>
              );
            }
            if (p.type === "select" && p.options) {
              return (
                <div key={p.name} className="space-y-1">
                  <label className="block text-[11px] font-medium text-[#334155]">{p.label}</label>
                  <select
                    value={String(val)}
                    onChange={(e) =>
                      setParams((prev) => ({ ...prev, [p.name]: e.target.value }))
                    }
                    className="w-full text-[11.5px] bg-white border border-[#CBD5E1] rounded px-2 py-1.5 text-[#0F172A] focus:outline-none focus:border-[#1D4ED8]"
                  >
                    {p.options.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              );
            }
            return null;
          })}
        </div>

        {/* Live Simulated KPIs */}
        {simResult && (
          <div className="space-y-2">
            <div className="grid grid-cols-2 gap-2">
              {simResult.kpis.map((kpi, idx) => (
                <div
                  key={idx}
                  className="bg-white border border-[#E2E8F0] rounded-md p-2 flex flex-col justify-between"
                >
                  <span className="text-[10px] text-[#64748B]">{kpi.label}</span>
                  <div className="mt-1 flex items-baseline gap-1.5 flex-wrap">
                    <span className="text-[14px] font-bold font-mono-num text-[#0F172A]">
                      {kpi.after}
                    </span>
                    <span
                      className={`text-[10px] font-mono-num font-medium ${
                        kpi.positive ? "text-[#059669]" : "text-[#D97706]"
                      }`}
                    >
                      {kpi.delta}
                    </span>
                  </div>
                  <span className="text-[9.5px] text-[#94A3B8] mt-0.5">原状：{kpi.before}</span>
                </div>
              ))}
            </div>

            <div className="text-[11px] text-[#334155] bg-[#F8FAFC] border border-[#E2E8F0] rounded p-2 leading-relaxed">
              <strong className="text-[#0F172A]">推演结论：</strong>
              {simResult.summary}
            </div>
          </div>
        )}

        {/* Dispatch CTA */}
        <button
          type="button"
          onClick={handleDispatchMock}
          disabled={dispatching || loading}
          className="w-full py-2 px-3 rounded-md bg-[#1D4ED8] hover:bg-[#1E40AF] disabled:opacity-60 text-white text-[12px] font-semibold flex items-center justify-center gap-1.5 shadow-xs transition-colors cursor-pointer"
        >
          {dispatching ? (
            <>
              <Play className="w-3.5 h-3.5 animate-pulse" />
              正在生成指令回执…
            </>
          ) : (
            <>
              <Send className="w-3.5 h-3.5" />
              模拟下发执行指令（写入审计日志）
            </>
          )}
        </button>

        {/* Mock Dispatch Receipt */}
        {simResult?.receipt && (
          <div className="bg-[#ECFDF5] border border-[#6EE7B7] rounded-md p-2.5 space-y-1">
            <div className="flex items-center justify-between">
              <span className="text-[11.5px] font-semibold text-[#065F46] flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" />
                模拟工单已下发
              </span>
              <span className="text-[10.5px] font-mono-num font-bold text-[#047857] bg-white px-1.5 py-0.5 rounded border border-[#A7F3D0]">
                {simResult.receipt.order_no}
              </span>
            </div>
            <p className="text-[10.5px] text-[#065F46] leading-snug">
              {simResult.receipt.summary}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
