"use client";

import { useState, useCallback, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Sidebar } from "@/components/sidebar";
import { api } from "@/lib/api";
import { Loader2, GitBranch, Play, AlertCircle } from "lucide-react";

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

export default function RepoPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repo_id as string;

  const [parseLoading, setParseLoading] = useState(false);
  const [graphLoading, setGraphLoading] = useState(false);
  const [runLoading, setRunLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [artifacts, setArtifacts] = useState<Record<string, string> | null>(null);
  const [graphBuilt, setGraphBuilt] = useState(false);
  const [recentRepos, setRecentRepos] = useState<string[]>([]);
  const [recentRuns, setRecentRuns] = useState<string[]>([]);

  const loadRecent = useCallback(() => {
    setRecentRepos(getRecentRepos());
    setRecentRuns(getRecentRuns());
  }, []);

  useEffect(() => {
    addRecentRepo(repoId);
    loadRecent();
  }, [repoId, loadRecent]);

  const loadArtifacts = useCallback(async () => {
    try {
      const res = await api.getRepoArtifacts(repoId);
      setArtifacts(res.artifacts || {});
    } catch {
      setArtifacts(null);
    }
  }, [repoId]);

  const loadGraph = useCallback(async () => {
    try {
      await api.getGraph(repoId);
      setGraphBuilt(true);
    } catch {
      setGraphBuilt(false);
    }
  }, [repoId]);

  useEffect(() => {
    loadArtifacts();
    loadGraph();
  }, [loadArtifacts, loadGraph]);

  const handleParse = useCallback(async () => {
    setParseLoading(true);
    setError(null);
    try {
      await api.parseRepo(repoId);
      await loadArtifacts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Parse failed");
    } finally {
      setParseLoading(false);
    }
  }, [repoId, loadArtifacts]);

  const handleBuildGraph = useCallback(async () => {
    setGraphLoading(true);
    setError(null);
    try {
      await api.buildGraph(repoId);
      setGraphBuilt(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Build graph failed");
    } finally {
      setGraphLoading(false);
    }
  }, [repoId]);

  const handleCreateRun = useCallback(async () => {
    setRunLoading(true);
    setError(null);
    try {
      const { run_id } = await api.initRun(repoId);
      addRecentRun(run_id);
      loadRecent();
      router.push(`/run/${run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create run failed");
    } finally {
      setRunLoading(false);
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

  const hasArtifacts = artifacts && Object.keys(artifacts).length > 0;

  return (
    <div className="flex h-screen">
      <Sidebar
        recentRepos={recentRepos}
        recentRuns={recentRuns}
        onRemoveRepo={handleRemoveRepo}
        onRemoveRun={handleRemoveRun}
      />
      <main className="flex flex-1 flex-col overflow-auto p-8">
        <div className="mx-auto w-full max-w-2xl space-y-6">
          <h1 className="text-2xl font-bold">Repository: {repoId}</h1>

          {error && (
            <div className="flex items-center gap-2 rounded-lg border border-destructive/50 bg-destructive/10 p-4 text-destructive">
              <AlertCircle className="h-5 w-5 shrink-0" />
              {error}
            </div>
          )}

          <Card>
            <CardHeader>
              <CardTitle>Repository Workspace</CardTitle>
              <CardDescription>
                Parse the repo, build the graph, then create a run to start the pipeline.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                <Button
                  onClick={handleParse}
                  disabled={parseLoading}
                >
                  {parseLoading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Parsing...
                    </>
                  ) : (
                    "Parse Repository"
                  )}
                </Button>
                <Button
                  variant="outline"
                  onClick={handleBuildGraph}
                  disabled={graphLoading || !hasArtifacts}
                >
                  {graphLoading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Building...
                    </>
                  ) : (
                    <>
                      <GitBranch className="mr-2 h-4 w-4" />
                      Build Graph
                    </>
                  )}
                </Button>
                <Button
                  variant="outline"
                  onClick={handleCreateRun}
                  disabled={runLoading || !graphBuilt}
                >
                  {runLoading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Creating...
                    </>
                  ) : (
                    <>
                      <Play className="mr-2 h-4 w-4" />
                      Create Run
                    </>
                  )}
                </Button>
              </div>
              {hasArtifacts && (
                <p className="text-sm text-muted-foreground">
                  Artifacts: {Object.keys(artifacts!).join(", ")}
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
