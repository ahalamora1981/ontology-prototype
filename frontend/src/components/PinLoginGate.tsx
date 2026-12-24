import React, { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  KeyRound,
  Loader2,
  Network,
  ShieldCheck,
} from "lucide-react";
import { api } from "../api/client";

interface Props {
  onAuthenticated: () => void;
}

export const PinLoginGate: React.FC<Props> = ({ onAuthenticated }) => {
  const [pin, setPin] = useState("");
  const [showPin, setShowPin] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = pin.trim();
    if (!cleaned || submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.verifyPin(cleaned);
      if (res.authenticated) {
        onAuthenticated();
      } else {
        setError("PIN 码验证失败，请重试");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "PIN 码不正确，请重试");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="min-h-screen w-screen bg-[#F4F6F9] flex flex-col items-center justify-center p-4"
      style={{
        backgroundImage: "radial-gradient(#CBD5E1 1px, transparent 1px)",
        backgroundSize: "20px 20px",
      }}
    >
      <div className="w-full max-w-[410px] bg-white border border-[#DFE4EC] rounded-xl shadow-sm overflow-hidden">
        {/* Top Accent Strip */}
        <div className="h-1 bg-gradient-to-r from-[#1D4ED8] via-[#4F46E5] to-[#059669]" />

        <div className="p-7 space-y-6">
          {/* Brand Header */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-lg bg-[#1D4ED8] flex items-center justify-center text-white shadow-xs">
                  <Network className="w-5 h-5" />
                </div>
                <div>
                  <div className="flex items-center gap-1.5">
                    <span className="text-[16px] font-bold tracking-tight text-[#0F172A]">
                      OntoBI Studio
                    </span>
                    <span className="text-[10px] font-mono-num font-semibold px-1.5 py-0.5 rounded bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE]">
                      V1
                    </span>
                  </div>
                  <p className="text-[11px] text-[#64748B]">
                    Ontology-Grounded AI for BI Workbench
                  </p>
                </div>
              </div>

              <span className="inline-flex items-center gap-1 text-[10.5px] font-medium text-[#047857] bg-[#ECFDF5] border border-[#A7F3D0] px-2 py-0.5 rounded-full">
                <ShieldCheck className="w-3 h-3" />
                PIN 门控
              </span>
            </div>

            <div className="pt-2 border-t border-[#F1F5F9]">
              <h1 className="text-[15px] font-semibold text-[#0F172A]">请输入访问 PIN 码</h1>
              <p className="text-[12px] text-[#64748B] mt-1 leading-relaxed">
                无需账号密码，输入演示专属访问 PIN 即可进入医药全链路供应链与跨行业 Ontology 问数工作台。
              </p>
            </div>
          </div>

          {/* PIN Input Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label
                htmlFor="pin-input"
                className="block text-[11.5px] font-medium text-[#334155]"
              >
                访问 PIN
              </label>
              <div className="relative">
                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-[#94A3B8]">
                  <KeyRound className="w-4 h-4" />
                </div>
                <input
                  id="pin-input"
                  type={showPin ? "text" : "password"}
                  value={pin}
                  onChange={(e) => {
                    setPin(e.target.value);
                    if (error) setError(null);
                  }}
                  autoFocus
                  autoComplete="off"
                  placeholder="请输入访问 PIN 码"
                  disabled={submitting}
                  className={`w-full pl-9 pr-10 py-2.5 text-[13.5px] font-mono-num tracking-wider bg-[#F8FAFC] focus:bg-white border rounded-lg text-[#0F172A] placeholder:text-[#94A3B8] placeholder:font-sans placeholder:tracking-normal focus:outline-none focus:ring-2 transition-all ${
                    error
                      ? "border-[#FCA5A5] focus:border-[#DC2626] focus:ring-[#DC2626]/15"
                      : "border-[#CBD5E1] focus:border-[#1D4ED8] focus:ring-[#1D4ED8]/15"
                  }`}
                />
                <button
                  type="button"
                  onClick={() => setShowPin((v) => !v)}
                  aria-label={showPin ? "隐藏 PIN" : "显示 PIN"}
                  className="absolute inset-y-0 right-0 pr-3 flex items-center text-[#64748B] hover:text-[#0F172A] cursor-pointer"
                >
                  {showPin ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className="flex items-center gap-2 text-[12px] text-[#B91C1C] bg-[#FEF2F2] border border-[#FECACA] rounded-lg px-3 py-2"
              >
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting || !pin.trim()}
              className="w-full py-2.5 px-4 rounded-lg bg-[#1D4ED8] hover:bg-[#1E40AF] disabled:opacity-50 text-white text-[13px] font-semibold flex items-center justify-center gap-2 shadow-xs transition-colors cursor-pointer"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  正在验证 PIN…
                </>
              ) : (
                <>
                  验证并进入工作台
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>
        </div>

        {/* Footer Strip */}
        <div className="px-7 py-3 bg-[#F8FAFC] border-t border-[#E2E8F0] flex items-center justify-between text-[10.5px] text-[#64748B]">
          <span>内置本体包：医药全链路供应链 · 新零售全渠道</span>
          <span className="font-mono-num">Jev 1.16 · Qwen3 · DeepSeek</span>
        </div>
      </div>
    </div>
  );
};
