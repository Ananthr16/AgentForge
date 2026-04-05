"use client";

import { useState, useCallback, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Sidebar } from "@/components/sidebar";
import { api } from "@/lib/api";
import { Upload, Loader2, Play, AlertCircle, FolderOpen, Trash2 } from "lucide-react";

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

export default function Home() {
  const router = useRouter();
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recentRepos, setRecentRepos] = useState<string[]>([]);
  const [recentRuns, setRecentRuns] = useState<string[]>([]);

  const loadRecent = useCallback(() => {
    setRecentRepos(getRecentRepos());
    setRecentRuns(getRecentRuns());
  }, []);

  useEffect(() => {
    loadRecent();
  }, [loadRecent]);

  const handleImport = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;
      setImporting(true);
      setError(null);
      try {
        const { repo_id } = await api.importRepo(file);
        addRecentRepo(repo_id);
        loadRecent();
        router.push(`/repo/${repo_id}`);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Import failed");
      } finally {
        setImporting(false);
        e.target.value = "";
      }
    },
    [router, loadRecent]
  );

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

  return (
    <div className="flex h-screen">
      <Sidebar
        recentRepos={recentRepos}
        recentRuns={recentRuns}
        onRemoveRepo={handleRemoveRepo}
        onRemoveRun={handleRemoveRun}
      />
      <main className="flex flex-1 flex-col overflow-auto p-8">
        <div className="mx-auto w-full max-w-2xl space-y-8">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">AgentForge</h1>
            <p className="mt-1.5 text-[13px] leading-relaxed text-muted-foreground">
              Import a repository, analyze it, generate tests, and produce repair plans.
            </p>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Import Repository</CardTitle>
              <CardDescription>
                Upload a zip file of your repository to get started.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <input
                  id="repo-import"
                  type="file"
                  accept=".zip"
                  className="hidden"
                  onChange={handleImport}
                  disabled={importing}
                />
                <Button
                  type="button"
                  disabled={importing}
                  onClick={() => document.getElementById("repo-import")?.click()}
                >
                  {importing ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Importing...
                    </>
                  ) : (
                    <>
                      <Upload className="mr-2 h-4 w-4" />
                      Choose ZIP file
                    </>
                  )}
                </Button>
              </div>
              {error && (
                <div className="flex items-center gap-2 text-destructive text-sm">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  {error}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Projects</CardTitle>
              <CardDescription>
                Open a previously imported repository.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {recentRepos.length === 0 ? (
                <p className="text-muted-foreground text-sm">No recent projects yet.</p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {recentRepos.map((id) => (
                    <div key={id} className="flex items-center gap-1 rounded-md border border-border px-2 py-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-8 px-2"
                        onClick={() => router.push(`/repo/${id}`)}
                      >
                        <FolderOpen className="mr-1.5 h-3.5 w-3.5" />
                        {id}
                      </Button>
                      <button
                        type="button"
                        data-repo-id={id}
                        onClick={(e) => {
                          const repoId = (e.currentTarget as HTMLButtonElement).getAttribute("data-repo-id");
                          if (!repoId) return;
                          if (!window.confirm("Delete this project? This will remove the repository and all its artifacts.")) return;
                          handleRemoveRepo(repoId);
                        }}
                        className="p-1.5 rounded opacity-60 hover:opacity-100 hover:text-destructive transition-colors touch-manipulation"
                        aria-label={`Delete project ${id}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Runs</CardTitle>
              <CardDescription>
                Continue from a previous pipeline run.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {recentRuns.length === 0 ? (
                <p className="text-muted-foreground text-sm">No recent runs yet.</p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {recentRuns.map((id) => (
                    <div key={id} className="flex items-center gap-1 rounded-md border border-border px-2 py-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-8 px-2"
                        onClick={() => router.push(`/run/${id}`)}
                      >
                        <Play className="mr-1.5 h-3.5 w-3.5" />
                        {id}
                      </Button>
                      <button
                        type="button"
                        data-run-id={id}
                        onClick={(e) => {
                          const runId = (e.currentTarget as HTMLButtonElement).getAttribute("data-run-id");
                          if (!runId) return;
                          if (!window.confirm("Delete this run? This will remove all artifacts and execution history.")) return;
                          handleRemoveRun(runId);
                        }}
                        className="p-1.5 rounded opacity-60 hover:opacity-100 hover:text-destructive transition-colors touch-manipulation"
                        aria-label={`Delete run ${id}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
