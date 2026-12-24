import React, { useEffect, useMemo, useState } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  Handle,
  MarkerType,
  Position,
  ReactFlow,
  type Edge,
  type Node,
  type NodeProps,
} from "@xyflow/react";
import { CheckCircle2, Database, Eye, ShieldCheck, Table2, X } from "lucide-react";
import { api } from "../api/client";
import type {
  FullOntologyResponse,
  HighlightSubgraph,
  OntologyEntity,
} from "../types/ontology";

interface EntityNodeData extends Record<string, unknown> {
  entity: OntologyEntity;
  stageColor: string;
  stageLabel: string;
  state: "default" | "active" | "alert" | "dimmed";
}

const EntityNode: React.FC<NodeProps> = ({ data }) => {
  const d = data as EntityNodeData;
  const { entity, stageColor, state } = d;

  const stateClasses =
    state === "alert"
      ? "border-[#DC2626] bg-[#FFF5F5] onto-node-alert"
      : state === "active"
        ? "border-[#1D4ED8] bg-white onto-node-active"
        : state === "dimmed"
          ? "border-[#E2E8F0] bg-white/80 opacity-35"
          : "border-[#CBD5E1] bg-white hover:border-[#64748B]";

  return (
    <div
      className={`w-[204px] rounded-md border transition-all duration-300 shadow-2xs overflow-hidden cursor-pointer ${stateClasses}`}
    >
      <Handle type="target" position={Position.Left} className="!w-2 !h-2 !bg-[#94A3B8] !border-white" />
      <div className="flex">
        <div
          className="w-1 shrink-0"
          style={{
            backgroundColor:
              state === "alert" ? "#DC2626" : state === "active" ? "#1D4ED8" : stageColor,
          }}
        />
        <div className="px-2.5 py-2 min-w-0 flex-1">
          <div className="flex items-center justify-between gap-1">
            <span className="text-[12px] font-semibold text-[#0F172A] truncate">
              {entity.label}
            </span>
            {state === "active" && (
              <span className="w-2 h-2 rounded-full bg-[#1D4ED8] shrink-0" />
            )}
            {state === "alert" && (
              <span className="w-2 h-2 rounded-full bg-[#DC2626] shrink-0" />
            )}
          </div>
          <div className="text-[10px] text-[#64748B] truncate">{entity.en_label || entity.id}</div>
          <div className="mt-1.5 flex items-center justify-between gap-1.5">
            <span className="text-[9.5px] font-mono-num text-[#475569] bg-[#F1F5F9] px-1.5 py-0.5 rounded truncate">
              {entity.physical_table}
            </span>
            <span className="text-[9.5px] font-mono-num text-[#64748B] shrink-0">
              {entity.row_count.toLocaleString()}行
            </span>
          </div>
        </div>
      </div>
      <Handle type="source" position={Position.Right} className="!w-2 !h-2 !bg-[#94A3B8] !border-white" />
    </div>
  );
};

const nodeTypes = { ontologyEntity: EntityNode };

interface Props {
  ontology: FullOntologyResponse;
  highlight: HighlightSubgraph | null;
  onClearHighlight?: () => void;
  compact?: boolean;
}

export const OntologyGraphPane: React.FC<Props> = ({
  ontology,
  highlight,
  onClearHighlight,
  compact = false,
}) => {
  const [selectedEntity, setSelectedEntity] = useState<OntologyEntity | null>(null);
  const [sampleRows, setSampleRows] = useState<Record<string, unknown>[] | null>(null);
  const [loadingSample, setLoadingSample] = useState(false);

  useEffect(() => {
    setSelectedEntity(null);
    setSampleRows(null);
  }, [ontology.domain.id]);

  const stageMap = useMemo(() => {
    const m: Record<string, { label: string; color: string }> = {};
    for (const st of ontology.stages) m[st.id] = { label: st.label, color: st.color };
    return m;
  }, [ontology.stages]);

  const hasHighlight = Boolean(highlight && highlight.entity_ids.length > 0);
  const isRootCause = highlight?.mode === "root_cause";

  const nodes: Node[] = useMemo(() => {
    const activeSet = new Set(highlight?.entity_ids || []);
    return ontology.entities.map((ent) => {
      const st = stageMap[ent.stage] || { label: ent.stage, color: "#475569" };
      let state: EntityNodeData["state"] = "default";
      if (hasHighlight) {
        if (activeSet.has(ent.id)) {
          state = isRootCause ? "alert" : "active";
        } else {
          state = "dimmed";
        }
      }
      return {
        id: ent.id,
        type: "ontologyEntity",
        position: ent.position,
        data: {
          entity: ent,
          stageColor: st.color,
          stageLabel: st.label,
          state,
        },
      };
    });
  }, [ontology.entities, stageMap, highlight, hasHighlight, isRootCause]);

  const edges: Edge[] = useMemo(() => {
    const activeRelSet = new Set(highlight?.relation_ids || []);
    return ontology.relations.map((rel) => {
      const active = hasHighlight && activeRelSet.has(rel.id);
      const dimmed = hasHighlight && !active;
      const strokeColor = active
        ? isRootCause
          ? "#DC2626"
          : "#1D4ED8"
        : dimmed
          ? "#E2E8F0"
          : "#94A3B8";
      return {
        id: rel.id,
        source: rel.from,
        target: rel.to,
        label: rel.label,
        animated: active,
        style: {
          stroke: strokeColor,
          strokeWidth: active ? 2.4 : 1.3,
          opacity: dimmed ? 0.35 : 1,
        },
        labelStyle: {
          fontSize: 9.5,
          fill: active ? (isRootCause ? "#B91C1C" : "#1D4ED8") : "#64748B",
          fontWeight: active ? 600 : 400,
        },
        labelBgStyle: {
          fill: "#F8FAFC",
          fillOpacity: dimmed ? 0.4 : 0.92,
        },
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: strokeColor,
          width: 14,
          height: 14,
        },
      };
    });
  }, [ontology.relations, highlight, hasHighlight, isRootCause]);

  const activeMetrics = useMemo(() => {
    if (!highlight?.metric_ids.length) return [];
    const set = new Set(highlight.metric_ids);
    return ontology.metrics.filter((m) => set.has(m.id));
  }, [highlight, ontology.metrics]);

  const activeRules = useMemo(() => {
    if (!highlight?.rule_ids.length) return [];
    const set = new Set(highlight.rule_ids);
    return ontology.rules.filter((r) => set.has(r.id));
  }, [highlight, ontology.rules]);

  const handleLoadSample = async (ent: OntologyEntity) => {
    setLoadingSample(true);
    try {
      const res = await api.getTableSample(ontology.domain.id, ent.physical_table, 4);
      setSampleRows(res.sample);
    } catch {
      setSampleRows([]);
    } finally {
      setLoadingSample(false);
    }
  };

  return (
    <div className="h-full flex flex-col bg-[#F8FAFC] relative">
      {/* Pane Header */}
      <div className="px-3.5 py-2.5 bg-white border-b border-[#DFE4EC] flex items-center justify-between gap-2 shrink-0">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-[12.5px] font-semibold text-[#0F172A]">
              语义本体拓扑图谱 (Ontology Graph)
            </h2>
            {hasHighlight && (
              <span
                className={`text-[10px] font-medium px-1.5 py-0.5 rounded border ${
                  isRootCause
                    ? "bg-[#FEF2F2] text-[#B91C1C] border-[#FECACA]"
                    : "bg-[#EFF6FF] text-[#1D4ED8] border-[#BFDBFE]"
                }`}
              >
                {isRootCause ? "根因溯源路径高亮" : `已激活 ${highlight!.entity_ids.length} 个实体`}
              </span>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2.5 mt-1">
            {ontology.stages.map((st) => (
              <span key={st.id} className="inline-flex items-center gap-1 text-[10px] text-[#64748B]">
                <span className="w-2 h-2 rounded-xs" style={{ backgroundColor: st.color }} />
                {st.label}
              </span>
            ))}
          </div>
        </div>
        {hasHighlight && onClearHighlight && (
          <button
            type="button"
            onClick={onClearHighlight}
            className="text-[11px] text-[#64748B] hover:text-[#0F172A] px-2 py-1 rounded border border-[#E2E8F0] hover:bg-[#F8FAFC] cursor-pointer whitespace-nowrap shrink-0"
          >
            重置高亮
          </button>
        )}
      </div>

      {/* React Flow Canvas */}
      <div className="flex-1 min-h-0 relative">
        <ReactFlow
          key={ontology.domain.id}
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          fitView
          fitViewOptions={{ padding: compact ? 0.16 : 0.12 }}
          minZoom={0.35}
          maxZoom={1.6}
          onNodeClick={(_, node) => {
            const ent = ontology.entities.find((e) => e.id === node.id) || null;
            setSelectedEntity(ent);
            setSampleRows(null);
          }}
        >
          <Background variant={BackgroundVariant.Dots} gap={18} size={1} color="#CBD5E1" />
          <Controls showInteractive={false} className="!bg-white !border !border-[#DFE4EC] !shadow-xs" />
        </ReactFlow>

        {/* Activated Certified Metrics & Rules Floating Pill Bar */}
        {hasHighlight && (activeMetrics.length > 0 || activeRules.length > 0) && (
          <div className="absolute top-2.5 left-2.5 right-2.5 pointer-events-none flex flex-wrap gap-1.5 z-10">
            {activeMetrics.map((m) => (
              <span
                key={m.id}
                className="pointer-events-auto inline-flex items-center gap-1 text-[10.5px] font-medium bg-white/95 backdrop-blur-xs text-[#047857] border border-[#A7F3D0] px-2 py-1 rounded-md shadow-xs"
              >
                <CheckCircle2 className="w-3 h-3 shrink-0" />
                认证指标：{m.label}
              </span>
            ))}
            {activeRules.map((r) => (
              <span
                key={r.id}
                className="pointer-events-auto inline-flex items-center gap-1 text-[10.5px] font-medium bg-white/95 backdrop-blur-xs text-[#B45309] border border-[#FDE68A] px-2 py-1 rounded-md shadow-xs"
              >
                <ShieldCheck className="w-3 h-3 shrink-0" />
                规则约束：{r.label}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Entity Detail Inspector Drawer (on node click) */}
      {selectedEntity && (
        <div className="shrink-0 bg-white border-t border-[#DFE4EC] p-3 max-h-[42%] overflow-y-auto shadow-sm">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[13px] font-semibold text-[#0F172A]">
                  {selectedEntity.label}
                </span>
                <span className="text-[10.5px] font-mono-num text-[#1D4ED8] bg-[#EFF6FF] px-1.5 py-0.5 rounded">
                  {selectedEntity.physical_table}
                </span>
                <span className="text-[10.5px] font-mono-num text-[#64748B]">
                  PK: {selectedEntity.primary_key}
                </span>
              </div>
              <p className="text-[11.5px] text-[#475569] mt-1">{selectedEntity.description}</p>
            </div>
            <button
              type="button"
              onClick={() => setSelectedEntity(null)}
              className="p-1 text-[#64748B] hover:text-[#0F172A] rounded hover:bg-[#F1F5F9] cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="mt-2 flex flex-wrap gap-1.5">
            {selectedEntity.key_attributes.map((attr) => (
              <span
                key={attr.name}
                className="text-[10.5px] bg-[#F8FAFC] border border-[#E2E8F0] px-2 py-0.5 rounded text-[#334155]"
              >
                <span className="font-mono-num text-[#0F172A]">{attr.name}</span>
                <span className="text-[#64748B] ml-1">{attr.label}</span>
              </span>
            ))}
          </div>

          <div className="mt-2.5 flex items-center justify-between">
            <span className="text-[10.5px] text-[#64748B] flex items-center gap-1">
              <Database className="w-3 h-3" />
              物理表记录数：<strong className="font-mono-num text-[#0F172A]">{selectedEntity.row_count.toLocaleString()}</strong>
            </span>
            <button
              type="button"
              onClick={() => handleLoadSample(selectedEntity)}
              disabled={loadingSample}
              className="inline-flex items-center gap-1 text-[11px] font-medium text-[#1D4ED8] hover:text-[#1E40AF] bg-[#EFF6FF] hover:bg-[#DBEAFE] px-2.5 py-1 rounded border border-[#BFDBFE] cursor-pointer"
            >
              <Eye className="w-3 h-3" />
              {loadingSample ? "读取中…" : "预览 DuckDB 样例数据"}
            </button>
          </div>

          {sampleRows && sampleRows.length > 0 && (
            <div className="mt-2 overflow-x-auto border border-[#E2E8F0] rounded">
              <table className="w-full text-[10px] border-collapse">
                <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0]">
                  <tr>
                    {Object.keys(sampleRows[0]).map((k) => (
                      <th key={k} className="px-2 py-1 text-left font-mono-num text-[#475569] whitespace-nowrap">
                        {k}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F1F5F9]">
                  {sampleRows.map((row, i) => (
                    <tr key={i}>
                      {Object.values(row).map((v, j) => (
                        <td key={j} className="px-2 py-1 font-mono-num text-[#334155] whitespace-nowrap">
                          {v === null || v === undefined ? "—" : String(v)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
