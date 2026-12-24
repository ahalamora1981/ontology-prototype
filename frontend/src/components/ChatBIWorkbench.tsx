import React, { useRef, useState } from "react";
import {
  ArrowUpRight,
  GitBranch,
  Loader2,
  Send,
  ShieldAlert,
  Sparkles,
  Zap,
} from "lucide-react";
import type {
  AskResponse,
  DemoQuestion,
  DrilldownHint,
  FullOntologyResponse,
  HighlightSubgraph,
} from "../types/ontology";
import { ABComparePanel } from "./ABComparePanel";
import { DecisionTelemetryBar } from "./DecisionTelemetryBar";

interface Props {
  ontology: FullOntologyResponse;
  history: AskResponse[];
  loading: boolean;
  abMode: boolean;
  onAsk: (question: string, overrideAb?: boolean) => void;
  onFocusHighlight: (h: HighlightSubgraph) => void;
  onTriggerDrilldown: (hint: DrilldownHint) => void;
}

const TAG_STYLES: Record<DemoQuestion["tag_type"], string> = {
  ab: "bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]",
  rule: "bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]",
  root_cause: "bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]",
  compliance: "bg-[#F0F9FF] text-[#0369A1] border-[#BAE6FD]",
  refusal: "bg-[#EEF2FF] text-[#4338CA] border-[#C7D2FE]",
};

export const ChatBIWorkbench: React.FC<Props> = ({
  ontology,
  history,
  loading,
  abMode,
  onAsk,
  onFocusHighlight,
  onTriggerDrilldown,
}) => {
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = input.trim();
    if (!q || loading) return;
    setInput("");
    onAsk(q);
    setTimeout(() => {
      scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
    }, 80);
  };

  const handleDemoClick = (dq: DemoQuestion) => {
    if (loading) return;
    onAsk(dq.question, dq.recommended_ab ? abMode : false);
    setTimeout(() => {
      scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
    }, 80);
  };

  return (
    <div className="h-full flex flex-col bg-[#F4F6F9] min-w-0">
      {/* Golden Demo Questions Strip */}
      <div className="px-4 py-2.5 bg-white border-b border-[#DFE4EC] shrink-0">
        <div className="flex items-center justify-between gap-2 mb-1.5">
          <span className="text-[11px] font-semibold text-[#475569] flex items-center gap-1.5">
            <Zap className="w-3.5 h-3.5 text-[#1D4ED8]" />
            快捷演示场景（点击一键体验 · {ontology.domain.short_name}）
          </span>
          <span className="text-[10.5px] text-[#64748B]">
            基准日期 <span className="font-mono-num">{ontology.domain.reference_date}</span>
          </span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {ontology.demo_questions.map((dq) => (
            <button
              key={dq.id}
              type="button"
              disabled={loading}
              onClick={() => handleDemoClick(dq)}
              title={`${dq.question}\n${dq.hint}`}
              className="group text-left bg-[#F8FAFC] hover:bg-[#EFF6FF] border border-[#E2E8F0] hover:border-[#93C5FD] rounded-md px-2.5 py-1.5 transition-all cursor-pointer disabled:opacity-50 max-w-full"
            >
              <div className="flex items-center gap-1.5">
                <span
                  className={`text-[9.5px] font-semibold px-1.5 py-0.2 rounded border shrink-0 ${TAG_STYLES[dq.tag_type]}`}
                >
                  {dq.tag}
                </span>
                <span className="text-[11.5px] text-[#1E293B] group-hover:text-[#1D4ED8] font-medium truncate max-w-[290px]">
                  {dq.question}
                </span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Main Conversation / Analysis Stream */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {history.length === 0 && !loading && (
          <div className="max-w-2xl mx-auto mt-6 bg-white border border-[#DFE4EC] rounded-xl p-6 shadow-2xs space-y-4">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-lg bg-[#EFF6FF] border border-[#BFDBFE] flex items-center justify-center text-[#1D4ED8]">
                <Sparkles className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-[15px] font-bold text-[#0F172A]">
                  {ontology.domain.name} · AI for BI 智能问数工作台
                </h2>
                <p className="text-[12px] text-[#64748B] mt-0.5">{ontology.domain.description}</p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2.5 pt-1">
              <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3">
                <div className="text-[10.5px] font-semibold text-[#4F46E5]">1. Qwen3-Embedding-8B</div>
                <div className="text-[12px] font-semibold text-[#0F172A] mt-0.5">本体语义召回</div>
                <p className="text-[11px] text-[#64748B] mt-1 leading-snug">
                  将口语提问映射到已认证实体、指标口径与合规规则，并实时点亮左侧图谱。
                </p>
              </div>
              <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3">
                <div className="text-[10.5px] font-semibold text-[#1D4ED8]">2. Jev 1.16 System 1</div>
                <div className="text-[12px] font-semibold text-[#0F172A] mt-0.5">亚秒级决策门控</div>
                <p className="text-[11px] text-[#64748B] mt-1 leading-snug">
                  ~240ms 并行输出校准概率：范围越界诚实拒答、口径陷阱预警与风险定级。
                </p>
              </div>
              <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded-lg p-3">
                <div className="text-[10.5px] font-semibold text-[#059669]">3. A/B 对比 + 根因 Action</div>
                <div className="text-[12px] font-semibold text-[#0F172A] mt-0.5">可信问数到决策闭环</div>
                <p className="text-[11px] text-[#64748B] mt-1 leading-snug">
                  同题对比裸库 vs 本体口径偏差，支持一键跨产运销图谱溯源与调拨推演。
                </p>
              </div>
            </div>

            <div className="pt-2 border-t border-[#F1F5F9] flex items-center justify-between text-[11.5px] text-[#475569]">
              <span>点击上方任意「快捷演示场景」或在下方输入自由业务问题即可开始。</span>
              <span className="font-mono-num text-[11px] text-[#64748B]">
                {ontology.domain.entity_count} 实体 · {ontology.domain.metric_count} 认证指标 · {ontology.domain.rule_count} 规则
              </span>
            </div>
          </div>
        )}

        {history.map((item, idx) => (
          <article
            key={`${item.session_id}-${idx}`}
            onClick={() => onFocusHighlight(item.highlight)}
            className="bg-white border border-[#DFE4EC] hover:border-[#CBD5E1] rounded-xl p-4 space-y-3 shadow-2xs transition-colors"
          >
            {/* Question Header */}
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-start gap-2.5 min-w-0">
                <span className="w-6 h-6 rounded-md bg-[#0F172A] text-white text-[11px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                  Q
                </span>
                <h3 className="text-[14px] font-semibold text-[#0F172A] leading-snug">
                  {item.question}
                </h3>
              </div>
              {item.highlight.entity_ids.length > 0 && (
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onFocusHighlight(item.highlight);
                  }}
                  className="text-[10.5px] text-[#1D4ED8] bg-[#EFF6FF] hover:bg-[#DBEAFE] border border-[#BFDBFE] px-2 py-0.5 rounded shrink-0 cursor-pointer"
                >
                  同步高亮图谱 ({item.highlight.entity_ids.length}实体)
                </button>
              )}
            </div>

            {/* System 1 Jev 1.16 + Embedding Telemetry */}
            <DecisionTelemetryBar
              telemetry={item.telemetry}
              retrieved={item.retrieved_concepts}
              totalLatencyMs={item.total_latency_ms}
            />

            {/* Refusal Branch */}
            {item.status === "refused" ? (
              <div className="bg-[#FEF2F2]/70 border border-[#FECACA] rounded-lg p-4 space-y-3">
                <div className="flex items-start gap-2.5">
                  <ShieldAlert className="w-5 h-5 text-[#DC2626] shrink-0 mt-0.5" />
                  <div>
                    <h4 className="text-[13px] font-semibold text-[#991B1B]">
                      超出当前本体覆盖边界 · 已确定性拒答（拒绝编造 SQL）
                    </h4>
                    <p className="text-[12px] text-[#7F1D1D] mt-1 leading-relaxed">
                      {item.refusal_reason}
                    </p>
                  </div>
                </div>

                {item.alternative_suggestions.length > 0 && (
                  <div className="pt-2 border-t border-[#FECACA]/80 space-y-2">
                    <div className="text-[11px] font-semibold text-[#475569]">
                      基于 Qwen3-Embedding 语义召回，推荐改为查询以下已认证指标：
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                      {item.alternative_suggestions.map((alt, i) => (
                        <button
                          key={i}
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onAsk(alt.suggested_question);
                          }}
                          className="text-left bg-white hover:bg-[#EFF6FF] border border-[#E2E8F0] hover:border-[#93C5FD] rounded-md p-2.5 transition-colors cursor-pointer"
                        >
                          <div className="flex items-center justify-between gap-1 text-[11.5px] font-semibold text-[#1D4ED8]">
                            <span className="truncate">{alt.metric_label}</span>
                            <ArrowUpRight className="w-3.5 h-3.5 shrink-0" />
                          </div>
                          <p className="text-[10.5px] text-[#64748B] mt-1 line-clamp-2">
                            {alt.suggested_question}
                          </p>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              item.ontology_arm && (
                <>
                  <ABComparePanel
                    ontologyArm={item.ontology_arm}
                    bareArm={item.bare_arm}
                    abComparison={item.ab_comparison}
                  />

                  {/* Root-Cause & Action Drilldown Trigger */}
                  {item.drilldown?.available && (
                    <div className="bg-gradient-to-r from-[#FEF2F2] via-[#FFFBEB] to-[#EFF6FF] border border-[#FCD34D] rounded-lg px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-3">
                      <div className="flex items-center gap-2 min-w-0">
                        <GitBranch className="w-4 h-4 text-[#DC2626] shrink-0" />
                        <span className="text-[12px] text-[#1E293B] font-medium">
                          {item.drilldown.reason}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onTriggerDrilldown(item.drilldown!);
                        }}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[#DC2626] hover:bg-[#B91C1C] text-white text-[12px] font-semibold shadow-xs transition-colors shrink-0 cursor-pointer"
                      >
                        <GitBranch className="w-3.5 h-3.5" />
                        {item.drilldown.label}
                      </button>
                    </div>
                  )}
                </>
              )
            )}
          </article>
        ))}

        {/* Loading State showing 3-stage tri-model pipeline */}
        {loading && (
          <div className="bg-white border border-[#BFDBFE] rounded-xl p-4 shadow-2xs space-y-2.5">
            <div className="flex items-center gap-2 text-[#1D4ED8] text-[12.5px] font-semibold">
              <Loader2 className="w-4 h-4 animate-spin" />
              三模型协同管线执行中…
            </div>
            <div className="grid grid-cols-3 gap-2 text-[11px]">
              <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded px-2.5 py-1.5 text-[#334155]">
                <span className="font-semibold text-[#4F46E5]">Step 1</span> · Qwen3-Emb 召回本体子图
              </div>
              <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded px-2.5 py-1.5 text-[#334155]">
                <span className="font-semibold text-[#1D4ED8]">Step 2</span> · Jev 1.16 System 1 门控
              </div>
              <div className="bg-[#F8FAFC] border border-[#E2E8F0] rounded px-2.5 py-1.5 text-[#334155]">
                <span className="font-semibold text-[#059669]">Step 3</span> · DeepSeek-V4.1 {abMode ? "A/B 并行" : "认证"} SQL 执行
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Sticky Bottom Input Bar */}
      <form
        onSubmit={handleSubmit}
        className="px-4 py-3 bg-white border-t border-[#DFE4EC] shrink-0 flex items-center gap-2.5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={loading}
          placeholder={`向「${ontology.domain.short_name}」本体提问（如：${ontology.demo_questions[0]?.question || "请输入业务指标或异常分析问题"}）`}
          className="flex-1 text-[13px] bg-[#F8FAFC] focus:bg-white border border-[#CBD5E1] focus:border-[#1D4ED8] rounded-lg px-3.5 py-2.5 text-[#0F172A] placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#1D4ED8]/15 transition-all"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="px-4 py-2.5 rounded-lg bg-[#1D4ED8] hover:bg-[#1E40AF] disabled:opacity-50 text-white text-[12.5px] font-semibold inline-flex items-center gap-1.5 shadow-xs transition-colors cursor-pointer"
        >
          <Send className="w-3.5 h-3.5" />
          发送问数
        </button>
      </form>
    </div>
  );
};
