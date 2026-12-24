import React, { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, Table2 } from "lucide-react";
import type { ChartSpec } from "../types/ontology";

const PALETTE = ["#1D4ED8", "#059669", "#D97706", "#4F46E5"];

interface Props {
  columns: string[];
  rows: Record<string, unknown>[];
  chart?: ChartSpec | null;
  compact?: boolean;
}

function formatCell(val: unknown): string {
  if (val === null || val === undefined) return "—";
  if (typeof val === "number") {
    if (Math.abs(val) >= 100000) {
      return `${(val / 10000).toLocaleString("zh-CN", { maximumFractionDigits: 2 })}万`;
    }
    if (Number.isInteger(val)) return val.toLocaleString("zh-CN");
    return val.toLocaleString("zh-CN", { maximumFractionDigits: 2 });
  }
  return String(val);
}

function formatTick(val: unknown): string {
  if (typeof val === "number") {
    if (Math.abs(val) >= 10000) return `${(val / 10000).toFixed(0)}万`;
    return String(val);
  }
  const s = String(val ?? "");
  return s.length > 10 ? s.slice(0, 9) + "…" : s;
}

export const ResultChartAndTable: React.FC<Props> = ({
  columns,
  rows,
  chart,
  compact = false,
}) => {
  const canChart =
    Boolean(chart) &&
    chart!.type !== "table" &&
    Boolean(chart!.x_key) &&
    (chart!.y_keys?.length ?? 0) > 0 &&
    rows.length > 0 &&
    rows.length <= 20;

  const [view, setView] = useState<"chart" | "table">(canChart ? "chart" : "table");

  if (!rows.length) {
    return (
      <div className="text-[12px] text-[#64748B] bg-[#F8FAFC] border border-dashed border-[#CBD5E1] rounded-md p-4 text-center">
        查询执行成功，但未返回符合条件的数据行。
      </div>
    );
  }

  const chartData = rows.slice(0, 12);

  return (
    <div className="space-y-2">
      {canChart && (
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold text-[#334155]">
            {chart?.title || "查询结果可视化"}
          </span>
          <div className="inline-flex bg-[#F1F5F9] p-0.5 rounded border border-[#E2E8F0]">
            <button
              type="button"
              onClick={() => setView("chart")}
              className={`px-2 py-0.5 rounded text-[11px] flex items-center gap-1 cursor-pointer ${
                view === "chart"
                  ? "bg-white text-[#1D4ED8] font-medium shadow-2xs"
                  : "text-[#64748B] hover:text-[#0F172A]"
              }`}
            >
              <BarChart3 className="w-3 h-3" />
              图表
            </button>
            <button
              type="button"
              onClick={() => setView("table")}
              className={`px-2 py-0.5 rounded text-[11px] flex items-center gap-1 cursor-pointer ${
                view === "table"
                  ? "bg-white text-[#1D4ED8] font-medium shadow-2xs"
                  : "text-[#64748B] hover:text-[#0F172A]"
              }`}
            >
              <Table2 className="w-3 h-3" />
              明细 ({rows.length})
            </button>
          </div>
        </div>
      )}

      {view === "chart" && canChart && chart ? (
        <div className={`w-full ${compact ? "h-48" : "h-56"} bg-white border border-[#E2E8F0] rounded-md p-2`}>
          <ResponsiveContainer width="100%" height="100%">
            {chart.type === "line" ? (
              <LineChart data={chartData} margin={{ top: 8, right: 14, left: 4, bottom: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis
                  dataKey={chart.x_key!}
                  tick={{ fontSize: 10, fill: "#475569" }}
                  tickFormatter={formatTick}
                  interval={0}
                  angle={chartData.length > 5 ? -18 : 0}
                  textAnchor={chartData.length > 5 ? "end" : "middle"}
                />
                <YAxis tick={{ fontSize: 10, fill: "#475569" }} tickFormatter={formatTick} width={54} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#CBD5E1",
                    borderRadius: 6,
                    fontSize: 11,
                  }}
                />
                {chart.y_keys.slice(0, 2).map((yk, i) => (
                  <Line
                    key={yk}
                    type="monotone"
                    dataKey={yk}
                    name={chart.y_labels?.[yk] || yk}
                    stroke={PALETTE[i % PALETTE.length]}
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                ))}
              </LineChart>
            ) : (
              <BarChart data={chartData} margin={{ top: 8, right: 14, left: 4, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis
                  dataKey={chart.x_key!}
                  tick={{ fontSize: 10, fill: "#475569" }}
                  tickFormatter={formatTick}
                  interval={0}
                  angle={chartData.length > 4 ? -16 : 0}
                  textAnchor={chartData.length > 4 ? "end" : "middle"}
                />
                <YAxis tick={{ fontSize: 10, fill: "#475569" }} tickFormatter={formatTick} width={54} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#CBD5E1",
                    borderRadius: 6,
                    fontSize: 11,
                  }}
                />
                {chart.y_keys.slice(0, 2).map((yk, i) => (
                  <Bar
                    key={yk}
                    dataKey={yk}
                    name={chart.y_labels?.[yk] || yk}
                    fill={PALETTE[i % PALETTE.length]}
                    radius={[4, 4, 0, 0]}
                    maxBarSize={38}
                  />
                ))}
              </BarChart>
            )}
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="overflow-x-auto border border-[#E2E8F0] rounded-md bg-white max-h-60 overflow-y-auto">
          <table className="w-full text-left border-collapse text-[11px]">
            <thead className="bg-[#F8FAFC] sticky top-0 border-b border-[#E2E8F0]">
              <tr>
                {columns.map((c) => (
                  <th key={c} className="px-2.5 py-1.5 font-semibold text-[#475569] whitespace-nowrap">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#F1F5F9]">
              {rows.slice(0, 20).map((r, idx) => (
                <tr key={idx} className="hover:bg-[#F8FAFC]">
                  {columns.map((c) => {
                    const v = r[c];
                    const isNum = typeof v === "number";
                    return (
                      <td
                        key={c}
                        className={`px-2.5 py-1.5 whitespace-nowrap ${
                          isNum ? "font-mono-num text-[#0F172A] text-right" : "text-[#334155]"
                        }`}
                      >
                        {formatCell(v)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
