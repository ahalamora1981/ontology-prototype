import React from "react";
import {
  Database,
  GitFork,
  Layers,
  Lock,
  MessageSquareText,
  Network,
  Sparkles,
} from "lucide-react";
import type { DomainSummary, HealthResponse } from "../types/ontology";

interface TopBarProps {
  domains: DomainSummary[];
  activeDomainId: string;
  onSelectDomain: (id: string) => void;
  activeTab: "bi" | "studio";
  onSelectTab: (tab: "bi" | "studio") => void;
  abMode: boolean;
  onToggleAbMode: () => void;
  health: HealthResponse | null;
  pinRequired?: boolean;
  onLogout?: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  domains,
  activeDomainId,
  onSelectDomain,
  activeTab,
  onSelectTab,
  abMode,
  onToggleAbMode,
  health,
  pinRequired = false,
  onLogout,
}) => {
  const activeDomain = domains.find((d) => d.id === activeDomainId);

  return (
    <header className="h-13 shrink-0 bg-white border-b border-[#DFE4EC] px-3.5 flex items-center justify-between gap-3 select-none z-20 overflow-x-auto">
      {/* Brand + Domain Pack Switcher */}
      <div className="flex items-center gap-2.5 shrink-0">
        <div className="flex items-center gap-2 shrink-0">
          <div className="w-7 h-7 rounded-md bg-[#1D4ED8] flex items-center justify-center text-white shadow-xs shrink-0">
            <Network className="w-4 h-4" />
          </div>
          <div className="leading-tight whitespace-nowrap">
            <div className="flex items-center gap-1.5">
              <span className="font-semibold text-[13.5px] tracking-tight text-[#0F172A]">
                OntoBI Studio
              </span>
              <span className="text-[10px] font-mono-num font-medium px-1.5 py-0.5 rounded bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]">
                V1
              </span>
            </div>
            <div className="hidden 2xl:block text-[10px] text-[#64748B]">
              Ontology-Grounded Analytics &amp; Decision Workbench
            </div>
          </div>
        </div>

        <div className="h-5 w-px bg-[#DFE4EC] shrink-0" />

        {/* Pluggable Industry Pack Switcher */}
        <div className="flex items-center gap-1.5 shrink-0">
          <span className="text-[11px] font-medium text-[#64748B] flex items-center gap-1 whitespace-nowrap">
            <Layers className="w-3.5 h-3.5 text-[#475569] shrink-0" />
            行业包
          </span>
          <select
            aria-label="切换行业本体包"
            value={activeDomainId}
            onChange={(e) => onSelectDomain(e.target.value)}
            className="text-[12px] font-medium text-[#0F172A] bg-[#F8FAFC] hover:bg-[#F1F5F9] border border-[#CBD5E1] rounded-md px-2 py-1 focus:outline-none focus:ring-2 focus:ring-[#1D4ED8]/20 focus:border-[#1D4ED8] cursor-pointer transition-colors max-w-[230px]"
          >
            {domains.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.entity_count}实体·{d.metric_count}指标)
              </option>
            ))}
          </select>
          {activeDomain && (
            <span className="hidden xl:inline-flex items-center gap-1 text-[11px] font-mono-num text-[#475569] bg-[#F8FAFC] border border-[#E2E8F0] px-2 py-1 rounded whitespace-nowrap">
              <Database className="w-3 h-3 text-[#64748B] shrink-0" />
              {activeDomain.total_rows.toLocaleString()} 行
            </span>
          )}
        </div>
      </div>

      {/* Center Navigation Tabs */}
      <nav className="flex items-center bg-[#F1F5F9] p-0.5 rounded-lg border border-[#E2E8F0] shrink-0">
        <button
          type="button"
          onClick={() => onSelectTab("bi")}
          className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-[12px] font-medium transition-all cursor-pointer whitespace-nowrap ${
            activeTab === "bi"
              ? "bg-white text-[#1D4ED8] shadow-xs border border-[#E2E8F0]"
              : "text-[#475569] hover:text-[#0F172A]"
          }`}
        >
          <MessageSquareText className="w-3.5 h-3.5 shrink-0" />
          智能问数 &amp; A/B 对比
        </button>
        <button
          type="button"
          onClick={() => onSelectTab("studio")}
          className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-[12px] font-medium transition-all cursor-pointer whitespace-nowrap ${
            activeTab === "studio"
              ? "bg-white text-[#1D4ED8] shadow-xs border border-[#E2E8F0]"
              : "text-[#475569] hover:text-[#0F172A]"
          }`}
        >
          <GitFork className="w-3.5 h-3.5 shrink-0" />
          本体治理画布 (Studio)
        </button>
      </nav>

      {/* Right Controls: Tri-Model Status + A/B Toggle + Lock */}
      <div className="flex items-center gap-2 shrink-0">
        <div
          className="hidden xl:flex items-center gap-1.5 text-[11px] bg-[#F8FAFC] border border-[#E2E8F0] px-2 py-1 rounded-md text-[#475569] whitespace-nowrap"
          title="三模型协同：Qwen3-Embedding-8B 语义召回 · Jev-1.16 System 1 决策门控 · DeepSeek-V4.1 System 2 推理"
        >
          <Sparkles className="w-3.5 h-3.5 text-[#4F46E5] shrink-0" />
          <span className="flex items-center gap-1">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                health?.models.embedding.configured ? "bg-[#059669]" : "bg-[#CBD5E1]"
              }`}
            />
            <span className="font-mono-num">Qwen3</span>
          </span>
          <span className="text-[#CBD5E1]">·</span>
          <span className="flex items-center gap-1">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                health?.models.decision.configured ? "bg-[#059669]" : "bg-[#CBD5E1]"
              }`}
            />
            <span className="font-mono-num">Jev-1.16</span>
          </span>
          <span className="text-[#CBD5E1]">·</span>
          <span className="flex items-center gap-1">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                health?.models.llm.configured ? "bg-[#059669]" : "bg-[#CBD5E1]"
              }`}
            />
            <span className="font-mono-num">DeepSeek</span>
          </span>
        </div>

        <button
          type="button"
          onClick={onToggleAbMode}
          className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border text-[12px] font-medium transition-all cursor-pointer whitespace-nowrap ${
            abMode
              ? "bg-[#EFF6FF] border-[#93C5FD] text-[#1D4ED8]"
              : "bg-white border-[#CBD5E1] text-[#475569] hover:bg-[#F8FAFC]"
          }`}
          title="开启后并行执行裸库 DDL（A组）与本体增强（B组），直观暴露口径差异"
        >
          <span
            className={`w-7 h-4 rounded-full p-0.5 transition-colors flex items-center shrink-0 ${
              abMode ? "bg-[#1D4ED8] justify-end" : "bg-[#CBD5E1] justify-start"
            }`}
          >
            <span className="w-3 h-3 rounded-full bg-white shadow-xs" />
          </span>
          A/B 对比
        </button>

        {pinRequired && onLogout && (
          <button
            type="button"
            onClick={onLogout}
            title="锁定并返回 PIN 登录页"
            className="flex items-center gap-1 px-2 py-1.5 rounded-md border border-[#E2E8F0] bg-[#F8FAFC] hover:bg-[#FEF2F2] hover:border-[#FECACA] text-[#475569] hover:text-[#B91C1C] text-[11.5px] font-medium transition-colors cursor-pointer whitespace-nowrap"
          >
            <Lock className="w-3.5 h-3.5 shrink-0" />
            锁定
          </button>
        )}
      </div>
    </header>
  );
};
