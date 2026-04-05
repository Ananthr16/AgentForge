const BASE_URL = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL || "http://localhost:8000";

type FetchApiOptions = Omit<RequestInit, "body"> & { json?: unknown };

async function fetchApi<T>(path: string, options?: FetchApiOptions): Promise<T> {
  const { json, ...rest } = options || {};
  const init: RequestInit = {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...rest.headers,
    },
    body: json !== undefined ? JSON.stringify(json) : undefined,
  };
  const res = await fetch(`${BASE_URL}${path}`, init);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error((err as { detail?: string }).detail || res.statusText);
  }
  return res.json() as Promise<T>;
}

async function fetchFormData<T>(path: string, formData: FormData): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error((err as { detail?: string }).detail || res.statusText);
  }
  return res.json() as Promise<T>;
}

export const api = {
  importRepo: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return fetchFormData<{ repo_id: string; name: string }>("/repos/import", fd);
  },
  deleteRepo: (repoId: string) =>
    fetchApi<{ status: string; repo_id: string }>(`/repos/${repoId}`, {
      method: "DELETE",
    }),
  parseRepo: (repoId: string) =>
    fetchApi<{ repo_id: string; status: string }>(`/repos/${repoId}/parse`, { method: "POST" }),
  getRepoArtifacts: (repoId: string) =>
    fetchApi<{ repo_id: string; artifacts: Record<string, string> }>(`/repos/${repoId}/artifacts`),
  buildGraph: (repoId: string) =>
    fetchApi<{ repo_id: string; status: string; node_count: number; edge_count: number }>(
      `/repos/${repoId}/graph`,
      { method: "POST" }
    ),
  getGraph: (repoId: string) =>
    fetchApi<{ repo_id: string; graph: unknown }>(`/repos/${repoId}/graph`),
  initRun: (repoId: string) =>
    fetchApi<{ run_id: string; repo_id: string; status: string }>("/runs/init", {
      method: "POST",
      json: { repo_id: repoId },
    }),
  getRunMemory: (runId: string) =>
    fetchApi<{ run_id: string; repo_id: string; status: string; memory: Record<string, unknown> }>(
      `/runs/${runId}/memory`
    ),
  loadRepoArtifacts: (runId: string) =>
    fetchApi<{ run_id: string; status: string; loaded_artifacts: string[] }>(
      `/runs/${runId}/memory/load-repo-artifacts`,
      { method: "POST" }
    ),
  buildRetrievalIndex: (runId: string) =>
    fetchApi<{ run_id: string; status: string; chunk_count: number }>(
      `/runs/${runId}/retrieval/index`,
      { method: "POST" }
    ),
  startOrchestration: (
    runId: string,
    maxIterations = 3,
    startFromStage?: string,
    customDirective?: string,
  ) =>
    fetchApi<{
      run_id: string;
      status: string;
      final_stage: string;
      iterations_completed: number;
      completed_stages: string[];
      failed_stage?: string;
    }>(`/runs/${runId}/orchestrate/start`, {
      method: "POST",
      json: {
        max_iterations: maxIterations,
        ...(startFromStage ? { start_from_stage: startFromStage } : {}),
        ...(customDirective ? { custom_directive: customDirective } : {}),
      },
    }),
  getOrchestrationStatus: (runId: string) =>
    fetchApi<{
      run_id: string;
      status: string;
      current_iteration: number;
      completed_stages: string[];
      failed_stage: string | null;
    }>(`/runs/${runId}/orchestrate/status`),
  getOrchestrationLog: (runId: string) =>
    fetchApi<{ run_id: string; entries: Array<Record<string, unknown>> }>(
      `/runs/${runId}/orchestrate/log`
    ),
  deleteRun: (runId: string) =>
    fetchApi<{ status: string; run_id: string }>(`/runs/${runId}`, {
      method: "DELETE",
    }),
  getExecutionLatest: (runId: string) =>
    fetchApi<{
      run_id: string;
      iteration: number | null;
      status: string;
      tests_passed: number;
      tests_failed: number;
      tests_errors: number;
      execution: Record<string, unknown>;
    }>(`/runs/${runId}/execution/latest`),
  getIterationExecution: (runId: string, iteration: number) =>
    fetchApi<{
      run_id: string;
      iteration: number;
      status: string;
      tests_passed: number;
      tests_failed: number;
      tests_errors: number;
      execution: Record<string, unknown>;
    }>(`/runs/${runId}/iterations/${iteration}/execution`),
  health: () => fetchApi<{ status: string }>("/health"),
};

/** Fetch artifact from Next.js API route (reads from backend data dir). */
export async function fetchArtifact(
  runId: string,
  filename: string
): Promise<unknown> {
  const res = await fetch(`/api/artifacts/${runId}/${encodeURIComponent(filename)}`);
  if (!res.ok) return undefined;
  return res.json();
}

/** Fetch execution log from Next.js API route. */
export async function fetchExecutionLog(runId: string): Promise<string> {
  const res = await fetch(`/api/artifacts/${runId}/execution-log`);
  return res.text();
}
