"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Sidebar } from "@/components/sidebar";
import { PipelineMonitor } from "@/components/pipeline-monitor";
import { Terminal } from "@/components/terminal";
import { WorkspaceTabs } from "@/components/workspace-tabs";
import { api, fetchArtifact, fetchExecutionLog } from "@/lib/api";
import { Play, Loader2, AlertCircle, CheckCircle2, XCircle, MessageSquareText, ChevronDown, ChevronUp } from "lucide-react";

// Map pipeline stages to which artifacts become available after that stage completes
const STAGE_TO_ARTIFACT: Record<string, string> = {
  repo_analysis: "repo_analysis.json",
  test_strategy: "test_strategy.json",
  test_generation: "generated_tests.json",
  execution_run: "execution_results.json",
  failure_analysis: "failure_analysis.json",
  repair_plan: "repair_plan.json",
  prompt_generation: "cursor_prompt.json",
};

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
  const [selectedTabId, setSelectedTabId] = useState<string>("summary");
  const [memoryOutputs, setMemoryOutputs] = useState<Record<string, unknown>>({});
  const [terminalLog, setTerminalLog] = useState("");
  const [artifactsLoading, setArtifactsLoading] = useState(false);
  const [customDirective, setCustomDirective] = useState("");
  const [showDirective, setShowDirective] = useState(false);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const fetchedArtifactsRef = useRef<Set<string>>(new Set());

  // Derived state (hoisted above refs/effects that use them)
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

  const isRunning = runStatus === "running" || orchestrateLoading;
  const isCompleted = runStatus === "completed";
  const isFailed = !!failedStage;

  const loadRecent = useCallback(() => {
    setRecentRepos(getRecentRepos());
    setRecentRuns(getRecentRuns());
  }, []);

  useEffect(() => {
    addRecentRun(runId);
    loadRecent();
  }, [loadRecent, runId]);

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

  // Only fetch artifacts for completed stages (avoids 404 flood)
  const loadArtifacts = useCallback(async (stages: string[]) => {
    const filesToFetch: string[] = [];
    for (const [stage, filename] of Object.entries(STAGE_TO_ARTIFACT)) {
      if (stages.includes(stage) && !fetchedArtifactsRef.current.has(filename)) {
        filesToFetch.push(filename);
      }
    }
    if (filesToFetch.length === 0) return;

    setArtifactsLoading(true);
    const loaded: Record<string, unknown> = {};
    const newlyAvailable: string[] = [];
    for (const filename of filesToFetch) {
      try {
        const data = await fetchArtifact(runId, filename);
        if (data !== undefined) {
          loaded[filename] = data;
          fetchedArtifactsRef.current.add(filename);
          const tabId = FILENAME_TO_TAB_ID[filename];
          if (tabId) newlyAvailable.push(tabId);
        }
      } catch {
        /* skip */
      }
    }
    if (Object.keys(loaded).length > 0) {
      setArtifacts((prev) => ({ ...prev, ...loaded }));
      setAvailableTabIds((prev) => {
        const next = new Set([...prev, ...newlyAvailable]);
        return [...next];
      });
    }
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

      // Only load artifacts for completed stages
      if (s.completed_stages && s.completed_stages.length > 0) {
        loadArtifacts(s.completed_stages);
        loadMemory();
      }

      // Only load terminal if execution has run
      if (s.completed_stages?.includes("execution_run") || s.completed_stages?.includes("execution_prepare")) {
        loadTerminal();
      }

      if (s.status === "completed" || s.failed_stage) {
        // Final load of all artifacts
        loadArtifacts(s.completed_stages);
        loadMemory();
        loadTerminal();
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
      pollRef.current = setInterval(pollStatus, 3000);
    }
    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [pollStatus]);

  useEffect(() => {
    setSelectedTabId("summary");
    setAvailableTabIds([]);
    setArtifacts({});
    fetchedArtifactsRef.current = new Set();
  }, [runId]);

  // Always switch to summary once pipeline completes
  const prevStatusRef = useRef(runStatus);
  useEffect(() => {
    if (runStatus === "completed" && prevStatusRef.current !== "completed") {
      setSelectedTabId("summary");
    }
    prevStatusRef.current = runStatus;
  }, [runStatus]);

  const startPipeline = useCallback(async (startFromStage?: string) => {
    setOrchestrateLoading(true);
    setError(null);
    // Only clear artifacts if starting from scratch
    if (!startFromStage) {
      fetchedArtifactsRef.current = new Set();
      setArtifacts({});
      setAvailableTabIds([]);
      setTerminalLog("");
    }
    try {
      await api.startOrchestration(
        runId,
        3,
        startFromStage || undefined,
        customDirective.trim() || undefined,
      );
      pollStatus();
      if (!pollRef.current) {
        pollRef.current = setInterval(pollStatus, 3000);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Start pipeline failed");
    } finally {
      setOrchestrateLoading(false);
    }
  }, [runId, pollStatus, customDirective]);

  const handleStartPipeline = useCallback(() => {
    startPipeline();
  }, [startPipeline]);

  const handleRerunFromStage = useCallback((stage: string) => {
    if (!window.confirm(`Re-run pipeline from "${stage.replace(/_/g, " ")}"? Stages before this will be skipped.`)) return;
    startPipeline(stage);
  }, [startPipeline]);

  const handleExportPrompt = useCallback((content: string) => {
    const blob = new Blob([content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "cursor-prompt.txt";
    a.click();
    URL.revokeObjectURL(url);
  }, []);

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
          {/* Header */}
          <div className="flex flex-col border-b border-border/50">
            <div className="flex items-center justify-between px-5 py-3.5">
              <div className="flex items-center gap-3">
                <h1 className="text-[15px] font-semibold tracking-tight text-foreground/90">
                  Run <span className="ml-1 font-mono text-[13px] text-muted-foreground">{runId.slice(0, 12)}</span>
                </h1>
                {isCompleted && (
                  <span className="flex items-center gap-1.5 rounded-full bg-green-500/15 px-2.5 py-1 text-[11px] font-semibold text-green-400">
                    <CheckCircle2 className="h-3 w-3" />
                    Complete
                  </span>
                )}
                {isFailed && (
                  <span className="flex items-center gap-1.5 rounded-full bg-red-500/15 px-2.5 py-1 text-[11px] font-semibold text-red-400">
                    <XCircle className="h-3 w-3" />
                    Failed: {failedStage?.replace(/_/g, " ")}
                  </span>
                )}
                {isRunning && (
                  <span className="flex items-center gap-1.5 rounded-full bg-blue-500/15 px-2.5 py-1 text-[11px] font-semibold text-blue-400">
                    <Loader2 className="h-3 w-3 animate-spin" />
                    {currentStage !== runStatus ? currentStage.replace(/_/g, " ") : "Starting..."}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2">
                {error && (
                  <span className="flex items-center gap-1.5 text-[12px] text-destructive">
                    <AlertCircle className="h-3.5 w-3.5" />
                    {error}
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => setShowDirective((v) => !v)}
                  className="flex items-center gap-1.5 rounded-lg border border-border/60 px-2.5 py-1.5 text-[11px] text-muted-foreground transition-colors hover:bg-muted/50 hover:text-foreground"
                  title="Custom directives for AI agents"
                >
                  <MessageSquareText className="h-3.5 w-3.5" />
                  Directives
                  {showDirective ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                </button>
                <Button
                  onClick={handleStartPipeline}
                  disabled={isRunning}
                  size="sm"
                  className="h-8 rounded-lg px-4 text-[12px] font-semibold"
                >
                  {isRunning ? (
                    <>
                      <Loader2 className="mr-2 h-3.5 w-3.5 animate-spin" />
                      Running...
                    </>
                  ) : isCompleted ? (
                    <>
                      <Play className="mr-2 h-3.5 w-3.5" />
                      Re-run
                    </>
                  ) : (
                    <>
                      <Play className="mr-2 h-3.5 w-3.5" />
                      Start Pipeline
                    </>
                  )}
                </Button>
              </div>
            </div>
            {/* Custom directive input */}
            {showDirective && (
              <div className="border-t border-border/40 bg-muted/20 px-5 py-3">
                <div className="flex items-start gap-3">
                  <MessageSquareText className="mt-1 h-4 w-4 shrink-0 text-muted-foreground/60" />
                  <div className="flex-1">
                    <textarea
                      value={customDirective}
                      onChange={(e) => setCustomDirective(e.target.value)}
                      placeholder="Add custom instructions for the AI agents... e.g., 'Focus on authentication endpoints' or 'Skip database migration tests'"
                      className="w-full resize-none rounded-lg border border-border/60 bg-background/80 px-3 py-2 text-[13px] leading-relaxed text-foreground placeholder:text-muted-foreground/40 focus:border-primary/50 focus:outline-none focus:ring-1 focus:ring-primary/20"
                      rows={2}
                    />
                    <p className="mt-1.5 text-[10px] text-muted-foreground/50">
                      These instructions will be prepended to every AI agent&apos;s task during the pipeline run.
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
          {/* Main content */}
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
                pipelineStarted={isRunning || isCompleted || isFailed}
              />
            </div>
            <div className="w-72 shrink-0 overflow-hidden">
              <PipelineMonitor
                completedStages={completedStages}
                failedStage={failedStage}
                currentStatus={currentStage}
                isRunning={isRunning}
                onRerunFromStage={handleRerunFromStage}
              />
            </div>
          </div>
          <div className="border-t border-border">
            <Terminal content={terminalLog} />
          </div>
        </div>
      </div>
    </div>
  );
}
