import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { api } from "../api/client";
import type { FullOntologyResponse, RetrievedConcept } from "../types/ontology";
import { OntologyGraphPane } from "./OntologyGraphPane";

interface Props {
  ontology: FullOntologyResponse;
}

export const OntologyStudioView: React.FC<Props> = ({ ontology }) => {
  const [subTab, setSubTab] = useState<"metrics" | "rules" | "actions" | "search">("metrics");
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<RetrievedConcept[] | null>(null);
  const [searchMs, setSearchMs] = useState<number | null>(null);
  const [searching, setSearching] = useState(false);

  const handleSemanticSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (!q) return;
    setSearching(true);
    try {
      const res = await api.retrieve(ontology.domain.id, q, 8);
      setSearchResults(res.concepts);
      setSearchMs(res.latency_ms);
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="flex-1 min-h-0 flex">
      {/* Left: Full Interactive Ontology Canvas */}
      <div className="w-[54%] border-r border-[#DFE4EC] h-full">
        <OntologyGraphPane ontology={ontology} highlight={null} />
      </div>

      {/* Right: Certified Governance Catalog & Embedding Playground */}
      <div className="w-[46%] h-full flex flex-col bg-white">
        <div className="px-4 py-2.5 border-b border-[#DFE4EC] flex items-center justify-between gap-2 shrink-0">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setSubTab("metrics")}
              className={`px-2.5 py-1 rounded-md text-[12px] font-medium cursor-pointer ${
                subTab === "metrics"
                  ? "bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]"
                  : "text-[#475569] hover:bg-[#F8FAFC]"
              }`}
            >
              认证指标 ({ontology.metrics.length})
            </button>
            <button
              type="button"
              onClick={() => setSubTab("rules")}
              className={`px-2.5 py-1 rounded-md text-[12px] font-medium cursor-pointer ${
                subTab === "rules"
                  ? "bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]"
                  : "text-[#475569] hover:bg-[#F8FAFC]"
              }`}
            >
              业务规则 ({ontology.rules.length})
            </button>
            <button
              type="button"
              onClick={() => setSubTab("actions")}
              className={`px-2.5 py-1 rounded-md text-[12px] font-medium cursor-pointer ${
                subTab === "actions"
                  ? "bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]"
                  : "text-[#475569] hover:bg-[#F8FAFC]"
              }`}
            >
              Action 模板 ({ontology.actions.length})
            </button>
            <button
              type="button"
              onClick={() => setSubTab("search")}
              className={`px-2.5 py-1 rounded-md text-[12px] font-medium inline-flex items-center gap-1 cursor-pointer ${
                subTab === "search"
                  ? "bg-[#EEF2FF] text-[#4338CA] border border-[#C7D2FE]"
                  : "text-[#475569] hover:bg-[#F8FAFC]"
              }`}
            >
              <Sparkles className="w-3 h-3" />
              Embedding 召回调试
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-[#F8FAFC]">
          {subTab === "metrics" &&
            ontology.metrics.map((m) => (
              <div key={m.id} className="bg-white border border-[#DFE4EC] rounded-lg p-3.5 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-[13px] font-semibold text-[#0F172A]">{m.label}</span>
                      <span className="inline-flex items-center gap-0.5 text-[10px] font-medium bg-[#ECFDF5] text-[#047857] border border-[#A7F3D0] px-1.5 py-0.5 rounded">
                        <CheckCircle2 className="w-3 h-3" />
                        Certified
                      </span>
                    </div>
                    <div className="text-[10.5px] font-mono-num text-[#64748B] mt-0.5">
                      ID: {m.id} · 归口：{m.owner} {m.unit ? `· 单位：${m.unit}` : ""}
                    </div>
                  </div>
                </div>
                <p className="text-[12px] text-[#334155] leading-relaxed">{m.formula_human}</p>
                {m.trap_warning && (
                  <div className="text-[11px] text-[#92400E] bg-[#FFFBEB] border border-[#FDE68A] rounded px-2.5 py-1.5 flex items-start gap-1.5">
                    <AlertTriangle className="w-3.5 h-3.5 text-[#D97706] shrink-0 mt-0.5" />
                    <span>防踩坑说明：{m.trap_warning}</span>
                  </div>
                )}
                <pre className="p-2 rounded bg-[#F8FAFC] border border-[#E2E8F0] text-[10.5px] font-mono-num text-[#1E293B] overflow-x-auto whitespace-pre-wrap">
                  {m.sql_snippet.trim()}
                </pre>
              </div>
            ))}

          {subTab === "rules" &&
            ontology.rules.map((r) => (
              <div key={r.id} className="bg-white border border-[#DFE4EC] rounded-lg p-3.5 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[13px] font-semibold text-[#0F172A] flex items-center gap-1.5">
                    <ShieldCheck className="w-4 h-4 text-[#D97706]" />
                    {r.label}
                  </span>
                  <span className="text-[10px] font-mono-num text-[#64748B] bg-[#F1F5F9] px-1.5 py-0.5 rounded">
                    {r.id}
                  </span>
                </div>
                <p className="text-[12px] text-[#334155] leading-relaxed">{r.condition_human}</p>
                <div className="flex flex-wrap gap-1.5">
                  {r.related_entities.map((eid) => (
                    <span
                      key={eid}
                      className="text-[10px] font-mono-num bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE] px-1.5 py-0.5 rounded"
                    >
                      {eid}
                    </span>
                  ))}
                </div>
              </div>
            ))}

          {subTab === "actions" &&
            ontology.actions.map((a) => (
              <div key={a.id} className="bg-white border border-[#DFE4EC] rounded-lg p-3.5 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[13px] font-semibold text-[#0F172A] flex items-center gap-1.5">
                    <SlidersHorizontal className="w-4 h-4 text-[#1D4ED8]" />
                    {a.label}
                  </span>
                  <span className="text-[10px] font-mono-num text-[#4F46E5] bg-[#EEF2FF] px-1.5 py-0.5 rounded">
                    {a.category}
                  </span>
                </div>
                <p className="text-[12px] text-[#334155]">{a.description}</p>
                <div className="flex flex-wrap gap-1.5">
                  {a.parameters.map((p) => (
                    <span
                      key={p.name}
                      className="text-[10.5px] bg-[#F8FAFC] border border-[#E2E8F0] px-2 py-0.5 rounded text-[#475569]"
                    >
                      参数：{p.label}（默认 {String(p.default)}）
                    </span>
                  ))}
                </div>
              </div>
            ))}

          {subTab === "search" && (
            <div className="space-y-3">
              <form onSubmit={handleSemanticSearch} className="flex gap-2">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="输入任意口语测试 Qwen3-Embedding-8B 召回（如：哪些救命药快断顿了 / 渠道压货）"
                  className="flex-1 text-[12px] bg-white border border-[#CBD5E1] rounded-md px-3 py-2 focus:outline-none focus:border-[#1D4ED8]"
                />
                <button
                  type="submit"
                  disabled={searching}
                  className="px-3.5 py-2 rounded-md bg-[#4F46E5] hover:bg-[#4338CA] text-white text-[12px] font-medium inline-flex items-center gap-1 cursor-pointer"
                >
                  <Search className="w-3.5 h-3.5" />
                  {searching ? "检索中…" : "测试召回"}
                </button>
              </form>

              {searchMs !== null && (
                <div className="text-[11px] font-mono-num text-[#64748B]">
                  Qwen3-Embedding-8B (dim=512) 混合检索耗时：{searchMs}ms
                </div>
              )}

              {searchResults && (
                <div className="space-y-2">
                  {searchResults.map((c) => (
                    <div
                      key={`${c.kind}-${c.id}`}
                      className="bg-white border border-[#E2E8F0] rounded-md p-3 flex items-start justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-1.5">
                          <span className="text-[10px] uppercase font-mono-num px-1.5 py-0.5 rounded bg-[#F1F5F9] text-[#475569]">
                            {c.kind}
                          </span>
                          <span className="text-[12.5px] font-semibold text-[#0F172A]">
                            {c.label}
                          </span>
                        </div>
                        <p className="text-[11px] text-[#64748B] mt-1 line-clamp-2">{c.detail}</p>
                      </div>
                      <span className="text-[12px] font-bold font-mono-num text-[#1D4ED8] bg-[#EFF6FF] border border-[#BFDBFE] px-2 py-0.5 rounded shrink-0">
                        {c.score.toFixed(3)}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
