import React, { useEffect, useRef, useState } from "react";
import { Loader2 } from "lucide-react";
import { api, UnauthorizedError } from "./api/client";
import { ChatBIWorkbench } from "./components/ChatBIWorkbench";
import { OntologyGraphPane } from "./components/OntologyGraphPane";
import { OntologyStudioView } from "./components/OntologyStudioView";
import { PinLoginGate } from "./components/PinLoginGate";
import { RootCauseDrawer } from "./components/RootCauseDrawer";
import { TopBar } from "./components/TopBar";
import type {
  AskResponse,
  DomainSummary,
  DrilldownHint,
  FullOntologyResponse,
  HealthResponse,
  HighlightSubgraph,
  RootCauseResponse,
} from "./types/ontology";

export default function App() {
  const [authChecked, setAuthChecked] = useState<boolean>(false);
  const [pinRequired, setPinRequired] = useState<boolean>(false);
  const [authenticated, setAuthenticated] = useState<boolean>(false);

  const [domains, setDomains] = useState<DomainSummary[]>([]);
  const [activeDomainId, setActiveDomainId] = useState<string>("pharma-supply-chain");
  const [ontology, setOntology] = useState<FullOntologyResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);

  const [activeTab, setActiveTab] = useState<"bi" | "studio">("bi");
  const [abMode, setAbMode] = useState<boolean>(true);

  const [historyByDomain, setHistoryByDomain] = useState<Record<string, AskResponse[]>>({});
  const [askLoading, setAskLoading] = useState<boolean>(false);
  const [highlight, setHighlight] = useState<HighlightSubgraph | null>(null);

  const [drawerOpen, setDrawerOpen] = useState<boolean>(false);
  const [rcLoading, setRcLoading] = useState<boolean>(false);
  const [rcData, setRcData] = useState<RootCauseResponse | null>(null);
  const [rcError, setRcError] = useState<string | null>(null);

  const sessionIdRef = useRef<string>(`onto-ui-${Math.random().toString(36).slice(2, 10)}`);

  // Step 1: Check PIN authentication status first
  useEffect(() => {
    api
      .authStatus()
      .then((res) => {
        setPinRequired(res.pin_required);
        setAuthenticated(res.authenticated);
      })
      .catch(() => {
        setPinRequired(true);
        setAuthenticated(false);
      })
      .finally(() => setAuthChecked(true));
  }, []);

  // Step 2: Load domains & health once authenticated
  useEffect(() => {
    if (!authenticated) return;
    Promise.all([api.listDomains(), api.health()])
      .then(([domRes, healthRes]) => {
        setDomains(domRes.domains);
        setHealth(healthRes);
        if (domRes.domains.length > 0 && !domRes.domains.some((d) => d.id === activeDomainId)) {
          setActiveDomainId(domRes.domains[0].id);
        }
      })
      .catch((err) => {
        if (err instanceof UnauthorizedError) {
          setAuthenticated(false);
        } else {
          console.error("Failed to load domains:", err);
        }
      });
  }, [authenticated]);

  // Step 3: Load full ontology whenever domain changes (while authenticated)
  useEffect(() => {
    if (!authenticated || !activeDomainId) return;
    setHighlight(null);
    setDrawerOpen(false);
    setRcData(null);
    api
      .getOntology(activeDomainId)
      .then((res) => setOntology(res))
      .catch((err) => {
        if (err instanceof UnauthorizedError) {
          setAuthenticated(false);
        } else {
          console.error("Failed to load ontology:", err);
        }
      });
  }, [authenticated, activeDomainId]);

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch {
      // ignore
    }
    setAuthenticated(false);
    setOntology(null);
    setDrawerOpen(false);
  };

  if (!authChecked) {
    return (
      <div className="h-screen w-screen flex items-center justify-center gap-2 bg-[#F4F6F9] text-[#475569] text-[13px]">
        <Loader2 className="w-5 h-5 animate-spin text-[#1D4ED8]" />
        正在校验工作台访问权限…
      </div>
    );
  }

  if (pinRequired && !authenticated) {
    return <PinLoginGate onAuthenticated={() => setAuthenticated(true)} />;
  }

  const currentHistory = historyByDomain[activeDomainId] || [];

  const handleAsk = async (question: string, overrideAb?: boolean) => {
    if (!activeDomainId) return;
    setAskLoading(true);
    try {
      const useAb = overrideAb !== undefined ? overrideAb : abMode;
      const res = await api.ask(activeDomainId, question, useAb, sessionIdRef.current);
      setHistoryByDomain((prev) => ({
        ...prev,
        [activeDomainId]: [...(prev[activeDomainId] || []), res],
      }));
      setHighlight(res.highlight);
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setAuthenticated(false);
        return;
      }
      console.error("Ask error:", err);
      alert(`问数请求失败：${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setAskLoading(false);
    }
  };

  const handleTriggerDrilldown = async (hint: DrilldownHint) => {
    setDrawerOpen(true);
    setRcLoading(true);
    setRcError(null);
    try {
      const res = await api.rootCause(activeDomainId, {
        entity_type: hint.entity_type,
        entity_id: hint.entity_id,
        location_id: hint.location_id,
      });
      setRcData(res);
      setHighlight(res.highlight);
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setAuthenticated(false);
        return;
      }
      setRcError(err instanceof Error ? err.message : String(err));
    } finally {
      setRcLoading(false);
    }
  };

  return (
    <div className="h-screen w-screen flex flex-col overflow-hidden bg-[#F4F6F9]">
      <TopBar
        domains={domains}
        activeDomainId={activeDomainId}
        onSelectDomain={setActiveDomainId}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        abMode={abMode}
        onToggleAbMode={() => setAbMode((v) => !v)}
        health={health}
        pinRequired={pinRequired}
        onLogout={handleLogout}
      />

      {!ontology ? (
        <div className="flex-1 flex items-center justify-center gap-2 text-[#475569] text-[13px]">
          <Loader2 className="w-5 h-5 animate-spin text-[#1D4ED8]" />
          正在加载行业本体模型与物理数仓映射…
        </div>
      ) : activeTab === "studio" ? (
        <OntologyStudioView ontology={ontology} />
      ) : (
        <main className="flex-1 min-h-0 flex overflow-hidden">
          {/* Left Pane: Interactive Ontology Graph with Live Subgraph Highlighting */}
          <section
            className={`${
              drawerOpen ? "w-[32%]" : "w-[38%]"
            } min-w-[320px] h-full border-r border-[#DFE4EC] transition-all duration-200 shrink-0`}
          >
            <OntologyGraphPane
              ontology={ontology}
              highlight={highlight}
              onClearHighlight={() => setHighlight(null)}
              compact
            />
          </section>

          {/* Center Pane: AI for BI & A/B Comparison Workbench */}
          <section className="flex-1 min-w-0 h-full">
            <ChatBIWorkbench
              ontology={ontology}
              history={currentHistory}
              loading={askLoading}
              abMode={abMode}
              onAsk={handleAsk}
              onFocusHighlight={(h) => setHighlight(h)}
              onTriggerDrilldown={handleTriggerDrilldown}
            />
          </section>

          {/* Right Slide-in Drawer: Root-Cause Traversal & Action Simulator */}
          <RootCauseDrawer
            open={drawerOpen}
            loading={rcLoading}
            data={rcData}
            error={rcError}
            onClose={() => setDrawerOpen(false)}
          />
        </main>
      )}
    </div>
  );
}
