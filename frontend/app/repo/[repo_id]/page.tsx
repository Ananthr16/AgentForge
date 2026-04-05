"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Sidebar } from "@/components/sidebar";
import { api } from "@/lib/api";
import { Loader2, GitBranch, Play, AlertCircle, Check, Circle, ArrowRight } from "lucide-react";
import { cn } from "@/lib/utils";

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

function addRecentRepo(id: string) {
  const list = getRecentRepos();
  const next = [id, ...list.filter((x) => x !== id)].slice(0, 10);
  localStorage.setItem(STORAGE_KEYS.recentRepos, JSON.stringify(next));
}

function addRecentRun(id: string) {
  const list = getRecentRuns();
  const next = [id, ...list.filter((x) => x !== id)].slice(0, 10);
  localStorage.setItem(STORAGE_KEYS.recentRuns, JSON.stringify(next));
}

function removeRecentRepo(id: string) {
  const list = getRecentRepos().filter((x) => x !== id);
  localStorage.setItem(STORAGE_KEYS.recentRepos, JSON.stringify(list));
}

function removeRecentRun(id: string) {
  const list = getRecentRuns().filter((x) => x !== id);
  localStorage.setItem(STORAGE_KEYS.recentRuns, JSON.stringify(list));
}

type StepState = "pending" | "running" | "done" | "error";

function StepIndicator({ state, label, description, stepNumber }: { state: StepState; label: string; description: string; stepNumber: number }) {
  return (
    <div className={cn(
      "flex items-start gap-3 rounded-lg border p-4 transition-colors",
      state === "running" && "border-blue-300 bg-blue-50 dark:border-blue-800 dark:bg-blue-950/20",
      state === "done" && "border-green-300 bg-green-50 dark:border-green-800 dark:bg-green-950/20",
      state === "error" && "border-red-300 bg-red-50 dark:border-red-800 dark:bg-red-950/20",
      state === "pending" && "border-border bg-card"
    )}>
      <div className="mt-0.5 shrink-0">
        {state === "done" && (
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
            <Check className="h-4 w-4 text-green-600" />
          </div>
        )}
        {state === "running" && (
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-100 dark:bg-blue-900/30">
            <Loader2 className="h-4 w-4 animate-spin text-blue-600" />
          </div>
        )}
        {state === "error" && (
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-red-100 dark:bg-red-900/30">
            <AlertCircle className="h-4 w-4 text-red-600" />
          </div>
        )}
        {state === "pending" && (
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-muted text-sm font-medium text-muted-foreground">
            {stepNumber}
          </div>
        )}
      </div>
      <div>
        <p className={cn(
          "font-medium",
          state === "running" && "text-blue-700 dark:text-blue-400",
          state === "done" && "text-green-700 dark:text-green-400",
          state === "error" && "text-red-700 dark:text-red-400"
        )}>
          {label}
        </p>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
    </div>
  );
}

export default function RepoPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repo_id as string;

  const [parseState, setParseState] = useState<StepState>("pending");
  const [graphState, setGraphState] = useState<StepState>("pending");
  const [runState, setRunState] = useState<StepState>("pending");
  const [error, setError] = useState<string | null>(null);
  const [artifacts, setArtifacts] = useState<Record<string, string> | null>(null);
  const [graphData, setGraphData] = useState<Record<string, unknown> | null>(null);
  const [recentRepos, setRecentRepos] = useState<string[]>([]);
  const [recentRuns, setRecentRuns] = useState<string[]>([]);
  const autoStarted = useRef(false);

  const loadRecent = useCallback(() => {
    setRecentRepos(getRecentRepos());
    setRecentRuns(getRecentRuns());
  }, []);

  useEffect(() => {
    addRecentRepo(repoId);
    loadRecent();
  }, [repoId, loadRecent]);

  // Check existing state on load
  const checkExistingState = useCallback(async () => {
    try {
      const res = await api.getRepoArtifacts(repoId);
      if (res.artifacts && Object.keys(res.artifacts).length > 0) {
        setArtifacts(res.artifacts);
        setParseState("done");
        // Check graph too
        try {
          const graphRes = await api.getGraph(repoId);
          if (graphRes.graph) {
            setGraphData(graphRes.graph as Record<string, unknown>);
            setGraphState("done");
          }
        } catch {
          // Graph not built yet
        }
        return true;
      }
    } catch {
      // Not parsed yet
    }
    return false;
  }, [repoId]);

  // Auto-start parse + build graph on page load if not already done
  const autoStart = useCallback(async () => {
    if (autoStarted.current) return;
    autoStarted.current = true;

    const alreadyParsed = await checkExistingState();
    if (alreadyParsed && graphData) return; // Everything done already

    if (!alreadyParsed) {
      // Step 1: Parse
      setParseState("running");
      setError(null);
      try {
        await api.parseRepo(repoId);
        const res = await api.getRepoArtifacts(repoId);
        setArtifacts(res.artifacts || {});
        setParseState("done");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Parse failed");
        setParseState("error");
        return;
      }
    }

    // Step 2: Build graph (only if parse succeeded and graph not done)
    if (graphState !== "done") {
      setGraphState("running");
      try {
        const graphRes = await api.buildGraph(repoId);
        setGraphState("done");
        // Fetch graph data for display
        try {
          const fullGraph = await api.getGraph(repoId);
          setGraphData(fullGraph.graph as Record<string, unknown>);
        } catch {
          // ok - graph was built but fetch failed
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Build graph failed");
        setGraphState("error");
      }
    }
  }, [repoId, checkExistingState, graphData, graphState]);

  useEffect(() => {
    autoStart();
  }, [autoStart]);

  const handleCreateRun = useCallback(async () => {
    setRunState("running");
    setError(null);
    try {
      const { run_id } = await api.initRun(repoId);
      addRecentRun(run_id);
      loadRecent();
      setRunState("done");
      router.push(`/run/${run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create run failed");
      setRunState("error");
    }
  }, [repoId, router, loadRecent]);

  const handleRemoveRepo = useCallback(
    async (deletedRepoId: string) => {
      removeRecentRepo(deletedRepoId);
      setRecentRepos((prev) => prev.filter((r) => r !== deletedRepoId));
      if (deletedRepoId === repoId) router.push("/");
      try {
        await api.deleteRepo(deletedRepoId);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Delete failed");
      }
    },
    [repoId, router]
  );

  const handleRemoveRun = useCallback(
    async (runId: string) => {
      removeRecentRun(runId);
      setRecentRuns((prev) => prev.filter((r) => r !== runId));
      try {
        await api.deleteRun(runId);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Delete failed");
      }
    },
    []
  );

  const canCreateRun = parseState === "done" && graphState === "done";

  return (
    <div className="flex h-screen">
      <Sidebar
        recentRepos={recentRepos}
        recentRuns={recentRuns}
        onRemoveRepo={handleRemoveRepo}
        onRemoveRun={handleRemoveRun}
      />
      <main className="flex flex-1 flex-col overflow-auto p-8">
        <div className="mx-auto w-full max-w-3xl space-y-6">
          <h1 className="text-2xl font-bold">Repository: {repoId}</h1>

          {error && (
            <div className="flex items-center gap-2 rounded-lg border border-destructive/50 bg-destructive/10 p-4 text-destructive">
              <AlertCircle className="h-5 w-5 shrink-0" />
              {error}
            </div>
          )}

          {/* Setup Steps */}
          <Card>
            <CardHeader>
              <CardTitle>Repository Setup</CardTitle>
              <CardDescription>
                Preparing your repository for test generation
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <StepIndicator
                state={parseState}
                label="Parse Repository"
                description="Analyzing code structure, endpoints, models, and dependencies"
                stepNumber={1}
              />
              <StepIndicator
                state={graphState}
                label="Build Knowledge Graph"
                description="Mapping relationships between modules, routes, and services"
                stepNumber={2}
              />

              {/* Graph summary when available */}
              {graphData && (
                <div className="rounded-lg border bg-muted/30 p-4">
                  <h4 className="mb-2 text-sm font-semibold flex items-center gap-2">
                    <GitBranch className="h-4 w-4" />
                    Knowledge Graph
                  </h4>
                  <div className="flex flex-wrap gap-4 text-sm">
                    {typeof (graphData as Record<string, unknown>).node_count === "number" && (
                      <span><strong>{String((graphData as Record<string, unknown>).node_count)}</strong> nodes</span>
                    )}
                    {typeof (graphData as Record<string, unknown>).edge_count === "number" && (
                      <span><strong>{String((graphData as Record<string, unknown>).edge_count)}</strong> edges</span>
                    )}
                    {Array.isArray((graphData as Record<string, unknown>).nodes) && (
                      <div className="flex flex-wrap gap-1">
                        {((graphData as Record<string, unknown>).nodes as Array<Record<string, unknown>>).slice(0, 10).map((node, i) => (
                          <code key={i} className="rounded bg-muted px-1.5 py-0.5 text-xs">
                            {String(node.label || node.id || node.name || `node_${i}`)}
                          </code>
                        ))}
                        {((graphData as Record<string, unknown>).nodes as unknown[]).length > 10 && (
                          <span className="text-xs text-muted-foreground">
                            +{((graphData as Record<string, unknown>).nodes as unknown[]).length - 10} more
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Artifacts summary */}
              {artifacts && Object.keys(artifacts).length > 0 && (
                <div className="rounded-lg border bg-muted/30 p-4">
                  <h4 className="mb-2 text-sm font-semibold">Parsed Artifacts</h4>
                  <div className="flex flex-wrap gap-1">
                    {Object.keys(artifacts).map((key) => (
                      <code key={key} className="rounded bg-muted px-1.5 py-0.5 text-xs">{key}</code>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Create Run */}
          <Card className={cn(!canCreateRun && "opacity-60")}>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Play className="h-5 w-5" />
                Start Test Generation
              </CardTitle>
              <CardDescription>
                Create a new run to generate tests, execute them, and produce repair plans
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Button
                onClick={handleCreateRun}
                disabled={!canCreateRun || runState === "running"}
                size="lg"
                className="w-full"
              >
                {runState === "running" ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Creating Run...
                  </>
                ) : (
                  <>
                    <ArrowRight className="mr-2 h-4 w-4" />
                    Create Run & Start Pipeline
                  </>
                )}
              </Button>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
