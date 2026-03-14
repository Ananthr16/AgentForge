"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Sidebar } from "@/components/sidebar";
import { PipelineMonitor } from "@/components/pipeline-monitor";
import { Terminal } from "@/components/terminal";
import { WorkspaceTabs } from "@/components/workspace-tabs";
import { api, fetchArtifact, fetchExecutionLog } from "@/lib/api";
import { Play, Loader2, AlertCircle } from "lucide-react";

const ARTIFACT_FILES = [
  "repo_analysis.json",
  "test_strategy.json",
  "generated_tests.json",
  "execution_results.json",
  "failure_analysis.json",
  "repair_plan.json",
  "cursor_prompt.json",
] as const;

const FILENAME_TO_TAB_ID: Record<string, string> = {
  "repo_analysis.json": "repository-analysis",
  "test_strategy.json": "test-strategy",
  "generated_tests.json": "generated-tests",
  "execution_results.json": "execution-results",
  "failure_analysis.json": "failure-analysis",
  "repair_plan.json": "repair-plan",
  "cursor_prompt.json": "cursor-prompt",
};

const STORAGE_KEYS = {
  recentRepos: "agentforge_recent_repos",
  recentRuns: "agentforge_recent_runs",
};

function getRecentRepos(): string[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEYS.recentRepos) || "[]");
  } catch {
    return [];
  }
}

function getRecentRuns(): string[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEYS.recentRuns) || "[]");
  } catch {
    return [];
  }
}

function removeRecentRepo(id: string) {
  const list = getRecentRepos().filter((x) => x !== id);
  localStorage.setItem(STORAGE_KEYS.recentRepos, JSON.stringify(list));
}

function removeRecentRun(id: string) {
  const list = getRecentRuns().filter((x) => x !== id);
  localStorage.setItem(STORAGE_KEYS.recentRuns, JSON.stringify(list));
}

function addRecentRun(id: string) {
  const list = getRecentRuns();
  const next = [id, ...list.filter((x) => x !== id)].slice(0, 10);
  localStorage.setItem(STORAGE_KEYS.recentRuns, JSON.stringify(next));
}

export default function RunPage() {
  const params = useParams();
  const router = useRouter();
  const runId = params.run_id as string;

  const [recentRepos, setRecentRepos] = useState<string[]>([]);
  const [recentRuns, setRecentRuns] = useState<string[]>([]);
  const [orchestrateLoading, setOrchestrateLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<{
    status: string;
    completed_stages: string[];
    failed_stage: string | null;
  } | null>(null);
  const [artifacts, setArtifacts] = useState<Record<string, unknown>>({});
  const [availableTabIds, setAvailableTabIds] = useState<string[]>([]);
  const [selectedTabId, setSelectedTabId] = useState<string>("repository-analysis");
  const [memoryOutputs, setMemoryOutputs] = useState<Record<string, unknown>>({});
  const [terminalLog, setTerminalLog] = useState("");
  const [artifactsLoading, setArtifactsLoading] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const loadRecent = useCallback(() => {
    setRecentRepos(getRecentRepos());
    setRecentRuns(getRecentRuns());
  }, []);

  useEffect(() => {
    loadRecent();
  }, [loadRecent]);

  const handleRemoveRepo = useCallback(
    async (repoId: string) => {
      removeRecentRepo(repoId);
      setRecentRepos((prev) => prev.filter((r) => r !== repoId));
      try {
        await api.deleteRepo(repoId);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Delete failed");
      }
    },
    []
  );

  const handleRemoveRun = useCallback(
    async (deletedRunId: string) => {
      removeRecentRun(deletedRunId);
      setRecentRuns((prev) => prev.filter((r) => r !== deletedRunId));
      const isCurrentRun = deletedRunId === runId;
      if (isCurrentRun) router.push("/");
      try {
        await api.deleteRun(deletedRunId);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Delete failed");
      }
    },
    [runId, router]
  );

  const loadArtifacts = useCallback(async () => {
    setArtifactsLoading(true);
    const loaded: Record<string, unknown> = {};
    const newlyAvailable: string[] = [];
    for (const filename of ARTIFACT_FILES) {
      try {
        const data = await fetchArtifact(runId, filename);
        if (data !== undefined) {
          loaded[filename] = data;
          const tabId = FILENAME_TO_TAB_ID[filename];
          if (tabId) newlyAvailable.push(tabId);
        }
      } catch {
        /* skip - do not remove tab, show error in content */
      }
    }
    setArtifacts((prev) => ({ ...prev, ...loaded }));
    setAvailableTabIds((prev) => {
      const next = new Set([...prev, ...newlyAvailable]);
      return [...next];
    });
    setArtifactsLoading(false);
  }, [runId]);

  const loadMemory = useCallback(async () => {
    try {
      const res = await api.getRunMemory(runId);
      const mem = (res as { memory?: Record<string, unknown> }).memory;
      const outputs = (mem?.final_outputs as Record<string, unknown>) || {};
      setMemoryOutputs(outputs);
      const newlyAvailable: string[] = [];
      if (outputs.cursor_prompt) newlyAvailable.push("cursor-prompt");
      if (outputs.repair_plan) newlyAvailable.push("repair-plan");
      if (newlyAvailable.length > 0) {
        setAvailableTabIds((prev) => {
          const next = new Set([...prev, ...newlyAvailable]);
          return [...next];
        });
      }
    } catch {
      /* skip */
    }
  }, [runId]);

  const loadTerminal = useCallback(async () => {
    try {
      const log = await fetchExecutionLog(runId);
      setTerminalLog(log);
    } catch {
      setTerminalLog("Failed to load execution log.");
    }
  }, [runId]);

  const pollStatus = useCallback(async () => {
    try {
      const s = await api.getOrchestrationStatus(runId);
      setStatus(s);
      loadArtifacts();
      loadMemory();
      loadTerminal();
      if (s.status === "completed" || s.failed_stage) {
        if (pollRef.current) {
          clearInterval(pollRef.current);
          pollRef.current = null;
        }
      }
    } catch {
      /* ignore */
    }
  }, [runId, loadArtifacts, loadMemory, loadTerminal]);

  useEffect(() => {
    pollStatus();
    if (!pollRef.current) {
      pollRef.current = setInterval(pollStatus, 2000);
    }
    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [pollStatus]);

  useEffect(() => {
    setSelectedTabId("repository-analysis");
    setAvailableTabIds([]);
    setArtifacts({});
  }, [runId]);

  useEffect(() => {
    loadArtifacts();
    loadMemory();
    loadTerminal();
  }, [loadArtifacts, loadMemory, loadTerminal]);

  useEffect(() => {
    if (
      availableTabIds.length > 0 &&
      !availableTabIds.includes(selectedTabId)
    ) {
      setSelectedTabId(availableTabIds[0]);
    }
  }, [availableTabIds, selectedTabId]);

  const handleStartPipeline = useCallback(async () => {
    setOrchestrateLoading(true);
    setError(null);
    try {
      await api.startOrchestration(runId, 3);
      pollStatus();
      if (!pollRef.current) {
        pollRef.current = setInterval(pollStatus, 2000);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Start pipeline failed");
    } finally {
      setOrchestrateLoading(false);
    }
  }, [runId, pollStatus]);

  const handleExportPrompt = useCallback((content: string) => {
    const blob = new Blob([content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "cursor-prompt.txt";
    a.click();
    URL.revokeObjectURL(url);
  }, []);

  const completedStages = status?.completed_stages ?? [];
  const failedStage = status?.failed_stage ?? null;
  const runStatus = status?.status ?? "idle";
  const STAGES = [
    "loading_repo_artifacts",
    "building_retrieval_index",
    "repo_analysis",
    "test_strategy",
    "test_generation",
    "execution_prepare",
    "execution_run",
    "failure_analysis",
    "refinement",
    "repair_plan",
    "prompt_generation",
    "completed",
  ];
  const currentStage =
    runStatus === "running"
      ? STAGES.find((s) => !completedStages.includes(s)) ?? "loading_repo_artifacts"
      : runStatus;

  return (
    <div className="flex h-screen flex-col">
      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          recentRepos={recentRepos}
          recentRuns={recentRuns}
          onRemoveRepo={handleRemoveRepo}
          onRemoveRun={handleRemoveRun}
        />
        <div className="flex flex-1 flex-col overflow-hidden">
          <div className="flex items-center justify-between border-b border-border px-4 py-2">
            <h1 className="text-lg font-semibold">Run: {runId}</h1>
            <div className="flex items-center gap-2">
              {error && (
                <span className="flex items-center gap-1 text-sm text-destructive">
                  <AlertCircle className="h-4 w-4" />
                  {error}
                </span>
              )}
              <Button
                onClick={handleStartPipeline}
                disabled={orchestrateLoading}
              >
                {orchestrateLoading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Starting...
                  </>
                ) : (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Run AgentForge Pipeline
                  </>
                )}
              </Button>
            </div>
          </div>
          <div className="flex flex-1 overflow-hidden">
            <div className="flex flex-1 flex-col overflow-hidden border-r border-border">
              <WorkspaceTabs
                runId={runId}
                artifacts={artifacts}
                memoryOutputs={memoryOutputs}
                loading={artifactsLoading}
                availableTabIds={availableTabIds}
                selectedTabId={selectedTabId}
                onSelectedTabIdChange={setSelectedTabId}
                onExportPrompt={handleExportPrompt}
              />
            </div>
            <div className="w-64 shrink-0 overflow-hidden">
              <PipelineMonitor
                completedStages={completedStages}
                failedStage={failedStage}
                currentStatus={currentStage}
              />
            </div>
          </div>
          <div className="border-t border-border p-4">
            <Terminal content={terminalLog} />
          </div>
        </div>
      </div>
    </div>
  );
}
