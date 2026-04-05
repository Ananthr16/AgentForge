"use client";

import { useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ArtifactViewer } from "@/components/artifact-viewer";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Download,
  Loader2,
  Copy,
  Check,
  FileCode,
  AlertTriangle,
  Wrench,
  MessageSquare,
  Search,
  Beaker,
  FlaskConical,
  LayoutDashboard,
  ChevronRight,
} from "lucide-react";
import { cn } from "@/lib/utils";

// ── helpers ──────────────────────────────────────────────────────────────────

/** Safely render any value – objects become readable strings, never React crash */
function renderItem(item: unknown): string {
  if (typeof item === "string") return item;
  if (item === null || item === undefined) return "";
  if (typeof item === "number" || typeof item === "boolean") return String(item);
  if (typeof item === "object") {
    const obj = item as Record<string, unknown>;
    const parts: string[] = [];
    for (const [k, v] of Object.entries(obj)) {
      if (v !== null && v !== undefined && v !== "") {
        parts.push(`${k}: ${typeof v === "string" ? v : JSON.stringify(v)}`);
      }
    }
    return parts.join(" — ");
  }
  return String(item);
}

/** Extract a string field safely */
function str(obj: Record<string, unknown>, key: string): string {
  const v = obj[key];
  if (typeof v === "string") return v;
  if (v !== null && v !== undefined) return JSON.stringify(v);
  return "";
}

/** Extract array safely */
function arr(obj: Record<string, unknown>, key: string): unknown[] {
  return Array.isArray(obj[key]) ? (obj[key] as unknown[]) : [];
}

// ── tab config ───────────────────────────────────────────────────────────────

const TAB_IDS = [
  "summary",
  "repository-analysis",
  "test-strategy",
  "generated-tests",
  "execution-results",
  "failure-analysis",
  "repair-plan",
  "cursor-prompt",
] as const;

type TabId = (typeof TAB_IDS)[number];

const ARTIFACT_MAP: Record<string, string> = {
  "repository-analysis": "repo_analysis.json",
  "test-strategy": "test_strategy.json",
  "generated-tests": "generated_tests.json",
  "execution-results": "execution_results.json",
  "failure-analysis": "failure_analysis.json",
  "repair-plan": "repair_plan.json",
  "cursor-prompt": "cursor_prompt.json",
};

const TAB_LABELS: Record<TabId, string> = {
  summary: "Summary",
  "repository-analysis": "Analysis",
  "test-strategy": "Strategy",
  "generated-tests": "Tests",
  "execution-results": "Results",
  "failure-analysis": "Failures",
  "repair-plan": "Repairs",
  "cursor-prompt": "Cursor Prompt",
};

const TAB_ICONS: Record<TabId, typeof Search> = {
  summary: LayoutDashboard,
  "repository-analysis": Search,
  "test-strategy": Beaker,
  "generated-tests": FileCode,
  "execution-results": FlaskConical,
  "failure-analysis": AlertTriangle,
  "repair-plan": Wrench,
  "cursor-prompt": MessageSquare,
};

type WorkspaceTabsProps = {
  runId: string;
  artifacts: Record<string, unknown>;
  memoryOutputs?: Record<string, unknown>;
  loading?: boolean;
  availableTabIds: string[];
  selectedTabId: string;
  onSelectedTabIdChange: (tabId: string) => void;
  onExportPrompt?: (content: string) => void;
  pipelineStarted?: boolean;
};

// ── copy button ──────────────────────────────────────────────────────────────

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <Button size="sm" variant="outline" onClick={handleCopy} className="h-8 text-xs">
      {copied ? (
        <>
          <Check className="mr-1.5 h-3 w-3 text-green-500" />
          Copied
        </>
      ) : (
        <>
          <Copy className="mr-1.5 h-3 w-3" />
          Copy
        </>
      )}
    </Button>
  );
}

// ── section card ─────────────────────────────────────────────────────────────

const SECTION_ICONS: Record<string, typeof Search> = {
  "Repository Overview": Search,
  "What Went Wrong": AlertTriangle,
  "Issues Identified": AlertTriangle,
  "How to Fix": Wrench,
  "Architecture Summary": Search,
  "Modules": FileCode,
  "Testing Targets": Beaker,
  "Risk Areas": AlertTriangle,
  "Test Strategy": Beaker,
  "Priority Routes": FlaskConical,
  "Coverage Map": LayoutDashboard,
  "Fixtures Needed": Wrench,
  "Environment Issues": AlertTriangle,
  "Root Causes": AlertTriangle,
  "Code Issues": FileCode,
  "Failure Clusters": AlertTriangle,
  "Issues Found": AlertTriangle,
  "Recommended Fixes": Wrench,
  "Validation Steps": FlaskConical,
};

function Section({
  title,
  variant = "default",
  count,
  children,
}: {
  title: string;
  variant?: "default" | "red" | "amber" | "green" | "blue";
  count?: number;
  children: React.ReactNode;
}) {
  const styles = {
    default: "border-border/60 bg-card/50",
    red: "border-red-500/20 bg-gradient-to-br from-red-950/15 to-red-950/5 dark:border-red-500/15",
    amber: "border-amber-500/20 bg-gradient-to-br from-amber-950/15 to-amber-950/5 dark:border-amber-500/15",
    green: "border-green-500/20 bg-gradient-to-br from-green-950/15 to-green-950/5 dark:border-green-500/15",
    blue: "border-blue-500/20 bg-gradient-to-br from-blue-950/15 to-blue-950/5 dark:border-blue-500/15",
  };
  const titleStyles = {
    default: "text-foreground/90",
    red: "text-red-400",
    amber: "text-amber-400",
    green: "text-green-400",
    blue: "text-blue-400",
  };
  const dotColor = {
    default: "bg-foreground/30",
    red: "bg-red-400",
    amber: "bg-amber-400",
    green: "bg-green-400",
    blue: "bg-blue-400",
  };
  const Icon = SECTION_ICONS[title];
  return (
    <div className={cn("rounded-xl border p-5", styles[variant])}>
      <div className="mb-3.5 flex items-center gap-2.5">
        {Icon ? (
          <Icon className={cn("h-4 w-4", titleStyles[variant])} />
        ) : (
          <span className={cn("h-2 w-2 rounded-full", dotColor[variant])} />
        )}
        <h3 className={cn("text-[13px] font-semibold uppercase tracking-wide", titleStyles[variant])}>{title}</h3>
        {count !== undefined && (
          <span className={cn(
            "ml-auto rounded-full px-2 py-0.5 text-[10px] font-bold tabular-nums",
            variant === "red" ? "bg-red-500/20 text-red-400" :
            variant === "green" ? "bg-green-500/20 text-green-400" :
            variant === "amber" ? "bg-amber-500/20 text-amber-400" :
            variant === "blue" ? "bg-blue-500/20 text-blue-400" :
            "bg-foreground/10 text-foreground/60"
          )}>{count}</span>
        )}
      </div>
      {children}
    </div>
  );
}

// ── summary view (consolidated) ──────────────────────────────────────────────

function SummaryView({ artifacts, memoryOutputs }: { artifacts: Record<string, unknown>; memoryOutputs: Record<string, unknown> }) {
  const exec = artifacts["execution_results.json"] as Record<string, unknown> | undefined;
  const failures = artifacts["failure_analysis.json"] as Record<string, unknown> | undefined;
  const repair = artifacts["repair_plan.json"] as Record<string, unknown> | undefined;
  const analysis = artifacts["repo_analysis.json"] as Record<string, unknown> | undefined;

  const passed = exec ? Number(exec.tests_passed ?? 0) : 0;
  const failed = exec ? Number(exec.tests_failed ?? 0) : 0;
  const errors = exec ? Number(exec.tests_errors ?? 0) : 0;
  const total = passed + failed + errors;
  const allPassed = total > 0 && failed === 0 && errors === 0;

  const rootCauses = failures ? arr(failures, "root_causes") : [];
  const envIssues = failures ? arr(failures, "environment_issues") : [];
  const codeIssues = failures ? arr(failures, "code_issues") : [];
  const issues = repair ? arr(repair, "issues") : [];
  const fixes = repair ? arr(repair, "recommended_fixes") : [];
  const archSummary = analysis && typeof analysis.architecture_summary === "string" ? analysis.architecture_summary : "";

  const hasAnyData = exec || failures || repair || analysis;
  if (!hasAnyData) {
    return (
      <div className="flex flex-col items-center justify-center p-16 text-center">
        <div className="mb-4 rounded-2xl bg-muted/50 p-5">
          <LayoutDashboard className="h-8 w-8 text-muted-foreground/50" />
        </div>
        <p className="text-[15px] font-semibold text-foreground/70">Pipeline Summary</p>
        <p className="mt-1.5 max-w-xs text-[13px] leading-relaxed text-muted-foreground">
          Results will appear here as the pipeline progresses. Start the pipeline to analyze your repository.
        </p>
      </div>
    );
  }

  const allIssues = [...rootCauses, ...envIssues, ...codeIssues];

  return (
    <div className="space-y-5 p-5">
      {/* Hero banner */}
      {exec && (
        <div className={cn(
          "relative overflow-hidden rounded-xl border p-5",
          allPassed
            ? "border-green-500/20 bg-gradient-to-r from-green-950/20 via-green-950/10 to-transparent"
            : "border-red-500/20 bg-gradient-to-r from-red-950/20 via-red-950/10 to-transparent"
        )}>
          <div className="flex items-center gap-5">
            <div className={cn(
              "flex h-14 w-14 items-center justify-center rounded-2xl text-xl font-bold shadow-lg",
              allPassed
                ? "bg-green-500/20 text-green-400 shadow-green-500/10"
                : "bg-red-500/20 text-red-400 shadow-red-500/10"
            )}>
              {allPassed ? "OK" : failed + errors}
            </div>
            <div className="flex-1">
              <p className={cn(
                "text-[15px] font-semibold",
                allPassed ? "text-green-400" : "text-red-400"
              )}>
                {allPassed ? "All Tests Passed" : `${failed + errors} Test${failed + errors > 1 ? "s" : ""} Need Attention`}
              </p>
              <div className="mt-2 flex gap-3">
                <span className="flex items-center gap-1.5 text-[12px]">
                  <span className="h-2 w-2 rounded-full bg-green-400" />
                  <span className="text-foreground/60">{passed} passed</span>
                </span>
                <span className="flex items-center gap-1.5 text-[12px]">
                  <span className="h-2 w-2 rounded-full bg-red-400" />
                  <span className="text-foreground/60">{failed} failed</span>
                </span>
                <span className="flex items-center gap-1.5 text-[12px]">
                  <span className="h-2 w-2 rounded-full bg-amber-400" />
                  <span className="text-foreground/60">{errors} errors</span>
                </span>
              </div>
            </div>
            {total > 0 && (
              <div className="hidden sm:block">
                <div className="flex h-12 gap-[2px] items-end">
                  {passed > 0 && <div className="rounded-t bg-green-500/60" style={{ width: `${Math.max(4, (passed / total) * 80)}px`, height: '100%' }} />}
                  {failed > 0 && <div className="rounded-t bg-red-500/60" style={{ width: `${Math.max(4, (failed / total) * 80)}px`, height: '100%' }} />}
                  {errors > 0 && <div className="rounded-t bg-amber-500/60" style={{ width: `${Math.max(4, (errors / total) * 80)}px`, height: '100%' }} />}
                </div>
                <p className="mt-1 text-center text-[10px] text-foreground/40">{total} total</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Repository overview */}
      {archSummary && (
        <Section title="Repository Overview" variant="blue">
          <p className="text-[13px] leading-[1.7] text-foreground/70">{archSummary}</p>
        </Section>
      )}

      {/* What went wrong */}
      {allIssues.length > 0 && (
        <Section title="What Went Wrong" variant="red" count={allIssues.length}>
          <div className="space-y-2.5">
            {rootCauses.map((item, i) => (
              <div key={`rc-${i}`} className="flex gap-3 rounded-lg bg-red-500/5 p-3 text-[13px]">
                <span className="mt-px flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-red-500/15 text-[10px] font-bold text-red-400">{i + 1}</span>
                <span className="leading-relaxed text-foreground/75">{renderItem(item)}</span>
              </div>
            ))}
            {envIssues.map((item, i) => (
              <div key={`env-${i}`} className="flex gap-3 rounded-lg bg-amber-500/5 p-3 text-[13px]">
                <span className="mt-px flex h-5 shrink-0 items-center rounded-md bg-amber-500/15 px-1.5 text-[10px] font-bold text-amber-400">ENV</span>
                <span className="leading-relaxed text-foreground/75">{renderItem(item)}</span>
              </div>
            ))}
            {codeIssues.map((item, i) => (
              <div key={`code-${i}`} className="flex gap-3 rounded-lg bg-red-500/5 p-3 text-[13px]">
                <ChevronRight className="mt-0.5 h-4 w-4 shrink-0 text-red-400/60" />
                <span className="leading-relaxed text-foreground/75">{renderItem(item)}</span>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* Issues identified from repair plan */}
      {issues.length > 0 && (
        <Section title="Issues Identified" variant="amber" count={issues.length}>
          <div className="space-y-2">
            {issues.map((item, i) => (
              <div key={i} className="flex gap-3 text-[13px]">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-amber-500/15 text-[10px] font-bold tabular-nums text-amber-400">{i + 1}</span>
                <span className="leading-relaxed text-foreground/75">{renderItem(item)}</span>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* How to fix */}
      {fixes.length > 0 && (
        <Section title="How to Fix" variant="green" count={fixes.length}>
          <div className="space-y-2.5">
            {fixes.map((item, i) => (
              <div key={i} className="flex gap-3 rounded-lg bg-green-500/5 p-3 text-[13px]">
                <span className="mt-px flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-green-500/15 text-[10px] font-bold tabular-nums text-green-400">{i + 1}</span>
                <span className="leading-relaxed text-foreground/75">{renderItem(item)}</span>
              </div>
            ))}
          </div>
        </Section>
      )}
    </div>
  );
}

// ── repo analysis ────────────────────────────────────────────────────────────

function RepoAnalysisView({ data }: { data: unknown }) {
  if (!data || typeof data !== "object") return <ArtifactViewer data={data} language="json" />;
  const d = data as Record<string, unknown>;
  const archSummary = typeof d.architecture_summary === "string" ? d.architecture_summary : null;
  const modules = arr(d, "modules") as Record<string, unknown>[];
  const testingTargets = arr(d, "testing_targets") as Record<string, unknown>[];
  const riskAreas = arr(d, "risk_areas");

  return (
    <div className="space-y-4 p-4">
      {archSummary && (
        <Section title="Architecture Summary">
          <p className="text-sm leading-relaxed text-foreground/80">{archSummary}</p>
        </Section>
      )}
      {modules.length > 0 && (
        <Section title="Modules">
          <div className="space-y-2">
            {modules.map((m, i) => (
              <div key={i} className="rounded border bg-muted/30 p-3">
                <p className="text-sm font-medium">{str(m, "name")}</p>
                {str(m, "description") && <p className="mt-0.5 text-xs text-muted-foreground">{str(m, "description")}</p>}
                {Array.isArray(m.files) && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {(m.files as unknown[]).map((f, j) => (
                      <code key={j} className="rounded bg-muted px-1.5 py-0.5 text-[11px]">{renderItem(f)}</code>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </Section>
      )}
      {testingTargets.length > 0 && (
        <Section title="Testing Targets">
          <div className="space-y-2">
            {testingTargets.map((t, i) => (
              <div key={i} className="flex items-start gap-2">
                <code className="rounded bg-muted px-1.5 py-0.5 text-[11px] font-medium">{str(t, "module")}</code>
                <div className="flex flex-wrap gap-1">
                  {arr(t, "targets").map((target, j) => (
                    <span key={j} className="rounded bg-blue-100 px-1.5 py-0.5 text-[11px] text-blue-700 dark:bg-blue-900/30 dark:text-blue-400">
                      {renderItem(target)}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Section>
      )}
      {riskAreas.length > 0 && (
        <Section title="Risk Areas" variant="amber">
          <ul className="list-disc space-y-1 pl-4 text-sm">
            {riskAreas.map((r, i) => <li key={i} className="text-foreground/80">{renderItem(r)}</li>)}
          </ul>
        </Section>
      )}
    </div>
  );
}

// ── test strategy ────────────────────────────────────────────────────────────

function TestStrategyView({ data }: { data: unknown }) {
  if (!data || typeof data !== "object") return <ArtifactViewer data={data} language="json" />;
  const d = data as Record<string, unknown>;
  const strategy = typeof d.test_strategy === "string" ? d.test_strategy : null;
  const coverageMap = arr(d, "coverage_map");
  const priorityRoutes = arr(d, "priority_routes");
  const fixtures = arr(d, "fixtures_needed");

  if (!strategy && coverageMap.length === 0 && priorityRoutes.length === 0) {
    return <ArtifactViewer data={data} language="json" />;
  }

  return (
    <div className="space-y-4 p-4">
      {strategy && (
        <Section title="Test Strategy">
          <p className="whitespace-pre-wrap text-sm leading-relaxed text-foreground/80">{strategy}</p>
        </Section>
      )}
      {priorityRoutes.length > 0 && (
        <Section title="Priority Routes" variant="blue">
          <div className="flex flex-wrap gap-1.5">
            {priorityRoutes.map((r, i) => (
              <code key={i} className="rounded bg-blue-100 px-2 py-0.5 text-[11px] text-blue-700 dark:bg-blue-900/30 dark:text-blue-400">
                {renderItem(r)}
              </code>
            ))}
          </div>
        </Section>
      )}
      {coverageMap.length > 0 && (
        <Section title="Coverage Map">
          <div className="space-y-2">
            {coverageMap.map((item, i) => (
              <div key={i} className="text-sm text-foreground/80">{renderItem(item)}</div>
            ))}
          </div>
        </Section>
      )}
      {fixtures.length > 0 && (
        <Section title="Fixtures Needed" variant="amber">
          <ul className="list-disc space-y-1 pl-4 text-sm">
            {fixtures.map((f, i) => <li key={i} className="text-foreground/80">{renderItem(f)}</li>)}
          </ul>
        </Section>
      )}
    </div>
  );
}

// ── generated tests ──────────────────────────────────────────────────────────

function GeneratedTestsView({ data }: { data: unknown }) {
  if (!data || typeof data !== "object") return <ArtifactViewer data={data} language="python" />;
  const d = data as { tests?: Array<{ file_path?: string; content?: string }>; assumptions?: string[] };
  if (!Array.isArray(d.tests) || d.tests.length === 0) {
    return <ArtifactViewer data={data} language="json" />;
  }
  const combined = d.tests
    .map((t) => (t.file_path ? `# ${t.file_path}\n\n` : "") + (t.content ?? ""))
    .join("\n\n# " + "=".repeat(60) + "\n\n");
  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-border bg-muted/30 px-4 py-2">
        <div className="flex items-center gap-3 text-sm">
          <span className="font-medium"><strong>{d.tests.length}</strong> test file(s) generated</span>
          {d.tests.map((t, i) => (
            <code key={i} className="rounded bg-muted px-1.5 py-0.5 text-[11px]">{t.file_path || `test_${i}.py`}</code>
          ))}
        </div>
      </div>
      <ArtifactViewer data={combined} language="python" className="flex-1" />
    </div>
  );
}

// ── execution results ────────────────────────────────────────────────────────

function ExecutionResultsView({ data }: { data: unknown }) {
  if (!data || typeof data !== "object") return <ArtifactViewer data={data} language="json" />;
  const d = data as Record<string, unknown>;
  const passed = Number(d.tests_passed ?? 0);
  const failed = Number(d.tests_failed ?? 0);
  const errors = Number(d.tests_errors ?? 0);
  const total = passed + failed + errors;
  const dep = d.dependency_install as Record<string, unknown> | undefined;

  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-border bg-muted/30 px-4 py-3">
        <div className="flex flex-wrap items-center gap-4">
          <span className={cn(
            "inline-flex items-center rounded-full px-2.5 py-1 text-xs font-bold",
            passed > 0 && failed === 0 && errors === 0
              ? "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
              : "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400"
          )}>
            {passed > 0 && failed === 0 && errors === 0 ? "ALL PASSED" : "ISSUES FOUND"}
          </span>
          <div className="flex gap-4 text-sm">
            <span className="text-green-600 dark:text-green-400"><strong>{passed}</strong> passed</span>
            <span className="text-red-600 dark:text-red-400"><strong>{failed}</strong> failed</span>
            <span className="text-amber-600 dark:text-amber-400"><strong>{errors}</strong> errors</span>
            <span className="text-muted-foreground"><strong>{total}</strong> total</span>
          </div>
          {typeof d.summary_line === "string" && (
            <span className="text-xs text-muted-foreground">{d.summary_line}</span>
          )}
        </div>
        {dep && dep.succeeded === false && typeof dep.message === "string" && (
          <div className="mt-2 rounded border border-amber-200 bg-amber-50 p-2 text-xs text-amber-800 dark:border-amber-800 dark:bg-amber-950/30 dark:text-amber-300">
            <strong>Dependency install issue:</strong> {(dep.message as string).slice(0, 300)}
          </div>
        )}
      </div>
      <ArtifactViewer data={data} language="json" className="flex-1" />
    </div>
  );
}

// ── failure analysis ─────────────────────────────────────────────────────────

function FailureAnalysisView({ data }: { data: unknown }) {
  if (!data || typeof data !== "object") return <ArtifactViewer data={data} language="json" />;
  const d = data as Record<string, unknown>;
  const envIssues = arr(d, "environment_issues");
  const codeIssues = arr(d, "code_issues");
  const rootCauses = arr(d, "root_causes");
  const clusters = arr(d, "failure_clusters");

  if (envIssues.length === 0 && codeIssues.length === 0 && rootCauses.length === 0 && clusters.length === 0) {
    return <ArtifactViewer data={data} language="json" />;
  }

  return (
    <div className="space-y-4 p-4">
      {envIssues.length > 0 && (
        <Section title="Environment Issues" variant="amber">
          <ul className="list-disc space-y-1 pl-4 text-sm">
            {envIssues.map((item, i) => <li key={i} className="text-foreground/80">{renderItem(item)}</li>)}
          </ul>
        </Section>
      )}
      {rootCauses.length > 0 && (
        <Section title="Root Causes" variant="red">
          <ul className="list-disc space-y-1 pl-4 text-sm">
            {rootCauses.map((item, i) => <li key={i} className="text-foreground/80">{renderItem(item)}</li>)}
          </ul>
        </Section>
      )}
      {codeIssues.length > 0 && (
        <Section title="Code Issues">
          <ul className="list-disc space-y-1 pl-4 text-sm">
            {codeIssues.map((item, i) => <li key={i} className="text-foreground/80">{renderItem(item)}</li>)}
          </ul>
        </Section>
      )}
      {clusters.length > 0 && (
        <Section title="Failure Clusters">
          <div className="space-y-2">
            {clusters.map((cluster, i) => (
              <div key={i} className="rounded border bg-muted/30 p-3 text-sm text-foreground/80">
                {renderItem(cluster)}
              </div>
            ))}
          </div>
        </Section>
      )}
    </div>
  );
}

// ── diff block ───────────────────────────────────────────────────────────────

function DiffBlock({ oldCode, newCode, file }: { oldCode: string; newCode: string; file?: string }) {
  return (
    <div className="overflow-hidden rounded-lg border border-border/60">
      {file && (
        <div className="border-b border-border/40 bg-muted/40 px-3 py-1.5">
          <code className="text-[11px] text-muted-foreground">{file}</code>
        </div>
      )}
      <div className="grid grid-cols-2 divide-x divide-border/40">
        <div className="bg-red-950/10 p-3">
          <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wide text-red-400/70">Before</p>
          <pre className="whitespace-pre-wrap break-words font-mono text-[11px] leading-relaxed text-red-300/80">{oldCode}</pre>
        </div>
        <div className="bg-green-950/10 p-3">
          <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wide text-green-400/70">After</p>
          <pre className="whitespace-pre-wrap break-words font-mono text-[11px] leading-relaxed text-green-300/80">{newCode}</pre>
        </div>
      </div>
    </div>
  );
}

// ── repair plan ──────────────────────────────────────────────────────────────

function RepairPlanView({ data }: { data: unknown }) {
  if (!data || typeof data !== "object") return <ArtifactViewer data={data} language="json" />;
  const d = data as Record<string, unknown>;
  const issues = arr(d, "issues");
  const fixes = arr(d, "recommended_fixes") as Record<string, unknown>[];
  const validation = arr(d, "validation_steps");

  if (issues.length === 0 && fixes.length === 0) {
    return <ArtifactViewer data={data} language="json" />;
  }

  // Separate fixes that have diff data from those without
  const fixesWithDiff = fixes.filter((f) => typeof f === "object" && f && (f.old_code || f.new_code));
  const fixesWithoutDiff = fixes.filter((f) => typeof f !== "object" || !f || (!f.old_code && !f.new_code));

  return (
    <div className="space-y-4 p-4">
      {issues.length > 0 && (
        <Section title="Issues Found" variant="red" count={issues.length}>
          <div className="space-y-2">
            {issues.map((item, i) => {
              const obj = typeof item === "object" && item ? (item as Record<string, unknown>) : null;
              return (
                <div key={i} className="rounded-lg bg-red-500/5 p-3">
                  <div className="flex items-start gap-2">
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-red-500/15 text-[10px] font-bold text-red-400">{i + 1}</span>
                    <div className="flex-1 text-[13px]">
                      {obj ? (
                        <>
                          {obj.file && <code className="mr-2 rounded bg-muted/50 px-1.5 py-0.5 text-[11px] text-foreground/60">{String(obj.file)}</code>}
                          {obj.function && <code className="mr-2 text-[11px] text-amber-400/70">{String(obj.function)}</code>}
                          {obj.severity && (
                            <span className={cn(
                              "mr-2 rounded px-1.5 py-0.5 text-[10px] font-bold uppercase",
                              String(obj.severity) === "high" ? "bg-red-500/20 text-red-400" :
                              String(obj.severity) === "medium" ? "bg-amber-500/20 text-amber-400" :
                              "bg-blue-500/20 text-blue-400"
                            )}>{String(obj.severity)}</span>
                          )}
                          {obj.description && <p className="mt-1.5 leading-relaxed text-foreground/70">{String(obj.description)}</p>}
                        </>
                      ) : (
                        <span className="leading-relaxed text-foreground/70">{renderItem(item)}</span>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </Section>
      )}
      {fixesWithDiff.length > 0 && (
        <Section title="Recommended Fixes" variant="green" count={fixes.length}>
          <div className="space-y-3">
            {fixesWithDiff.map((fix, i) => (
              <div key={`diff-${i}`} className="space-y-2">
                <div className="flex items-start gap-2 text-[13px]">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-green-500/15 text-[10px] font-bold text-green-400">{i + 1}</span>
                  <div className="flex-1">
                    {fix.file ? <code className="mr-2 rounded bg-muted/50 px-1.5 py-0.5 text-[11px] text-foreground/60">{String(fix.file)}</code> : null}
                    {fix.description ? <span className="leading-relaxed text-foreground/70">{String(fix.description)}</span> : null}
                  </div>
                </div>
                <DiffBlock
                  oldCode={String(fix.old_code || "")}
                  newCode={String(fix.new_code || "")}
                  file={fix.file ? String(fix.file) : undefined}
                />
              </div>
            ))}
            {fixesWithoutDiff.map((item, i) => (
              <div key={`nodiff-${i}`} className="flex gap-2 text-[13px]">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-green-500/15 text-[10px] font-bold text-green-400">{fixesWithDiff.length + i + 1}</span>
                <span className="leading-relaxed text-foreground/70">{renderItem(item)}</span>
              </div>
            ))}
          </div>
        </Section>
      )}
      {fixesWithDiff.length === 0 && fixes.length > 0 && (
        <Section title="Recommended Fixes" variant="green" count={fixes.length}>
          <div className="space-y-2">
            {fixes.map((item, i) => (
              <div key={i} className="flex gap-2 text-[13px]">
                <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-green-500/15 text-[10px] font-bold text-green-400">{i + 1}</span>
                <span className="leading-relaxed text-foreground/70">{renderItem(item)}</span>
              </div>
            ))}
          </div>
        </Section>
      )}
      {validation.length > 0 && (
        <Section title="Validation Steps">
          <div className="space-y-2">
            {validation.map((item, i) => (
              <div key={i} className="flex gap-2 text-[13px]">
                <span className="mt-0.5 shrink-0 font-mono text-xs text-muted-foreground">{i + 1}.</span>
                <span className="text-foreground/80">{renderItem(item)}</span>
              </div>
            ))}
          </div>
        </Section>
      )}
    </div>
  );
}

// ── cursor prompt ────────────────────────────────────────────────────────────

function CursorPromptView({ data, onExport }: { data: unknown; onExport?: (content: string) => void }) {
  let promptText = "";
  let summary = "";

  if (typeof data === "string") {
    promptText = data;
  } else if (data && typeof data === "object") {
    const d = data as Record<string, unknown>;
    if (typeof d.cursor_prompt === "string") promptText = d.cursor_prompt;
    else if (typeof d.prompt === "string") promptText = d.prompt;
    else promptText = JSON.stringify(data, null, 2);
    if (typeof d.summary === "string") summary = d.summary;
  }

  if (!promptText) {
    return (
      <div className="flex items-center justify-center p-8 text-muted-foreground">
        No cursor prompt generated yet.
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-border bg-muted/30 px-4 py-2">
        <span className="text-sm font-medium">Paste this into Cursor to fix your code</span>
        <div className="flex gap-2">
          <CopyButton text={promptText} />
          {onExport && (
            <Button size="sm" variant="outline" className="h-8 text-xs" onClick={() => onExport(promptText)}>
              <Download className="mr-1.5 h-3 w-3" />
              Export .txt
            </Button>
          )}
        </div>
      </div>
      {summary && (
        <div className="border-b border-border bg-blue-50 px-4 py-2 dark:bg-blue-950/20">
          <p className="text-sm text-blue-700 dark:text-blue-400"><strong>Summary:</strong> {summary}</p>
        </div>
      )}
      <ScrollArea className="flex-1">
        <div className="p-4">
          <pre className="whitespace-pre-wrap break-words rounded-lg border bg-zinc-950 p-4 font-mono text-xs leading-relaxed text-zinc-100">
            {promptText}
          </pre>
        </div>
      </ScrollArea>
    </div>
  );
}

// ── main component ───────────────────────────────────────────────────────────

export function WorkspaceTabs({
  runId,
  artifacts,
  memoryOutputs = {},
  loading = false,
  availableTabIds,
  selectedTabId,
  onSelectedTabIdChange,
  onExportPrompt,
  pipelineStarted = false,
}: WorkspaceTabsProps) {
  const getArtifactData = (tabId: string): unknown => {
    const filename = ARTIFACT_MAP[tabId];
    if (filename && artifacts[filename] !== undefined) return artifacts[filename];
    if (tabId === "cursor-prompt" && memoryOutputs.cursor_prompt) return memoryOutputs.cursor_prompt;
    if (tabId === "repair-plan" && memoryOutputs.repair_plan) return memoryOutputs.repair_plan;
    return undefined;
  };

  // Summary is available as soon as any artifact exists
  const hasAnyArtifact = availableTabIds.length > 0;
  const effectiveAvailable = hasAnyArtifact ? ["summary", ...availableTabIds] : availableTabIds;

  const tabIdsToShow = TAB_IDS;
  const activeTabId = tabIdsToShow.includes(selectedTabId as TabId) ? selectedTabId : tabIdsToShow[0];

  return (
    <Tabs
      value={activeTabId}
      onValueChange={(v) => onSelectedTabIdChange(String(v))}
      className="flex h-full flex-col"
    >
      <TabsList className="w-full justify-start overflow-x-auto border-b border-border rounded-none bg-transparent p-0 h-auto">
        {tabIdsToShow.map((id) => {
          const Icon = TAB_ICONS[id];
          const hasData = effectiveAvailable.includes(id);
          return (
            <TabsTrigger
              key={id}
              value={id}
              disabled={!hasData}
              className={cn(
                "rounded-none border-b-2 border-transparent px-3 py-2 text-xs font-medium tracking-tight",
                "data-[state=active]:border-primary data-[state=active]:bg-transparent",
                !hasData && "opacity-30"
              )}
            >
              <Icon className="mr-1.5 h-3.5 w-3.5" />
              {TAB_LABELS[id]}
            </TabsTrigger>
          );
        })}
      </TabsList>
      <div className="flex-1 overflow-hidden">
        {tabIdsToShow.map((id) => (
          <TabsContent key={id} value={id} className="mt-0 h-full data-[state=inactive]:hidden">
            {id === "summary" ? (
              <ScrollArea className="h-full">
                <SummaryView artifacts={artifacts} memoryOutputs={memoryOutputs} />
              </ScrollArea>
            ) : loading && !getArtifactData(id) ? (
              <div className="flex items-center justify-center p-8">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
              </div>
            ) : !getArtifactData(id) ? (
              <div className="flex flex-col items-center justify-center p-8 text-muted-foreground">
                <div className="mb-2 rounded-full bg-muted p-3">
                  {(() => { const Icon = TAB_ICONS[id]; return <Icon className="h-5 w-5" />; })()}
                </div>
                <p className="text-sm font-medium">
                  {pipelineStarted ? "Processing..." : "Waiting for pipeline"}
                </p>
                <p className="mt-0.5 text-xs">
                  {pipelineStarted
                    ? "This stage is still running. Results will appear automatically."
                    : "Click \"Start Pipeline\" to begin analysis."}
                </p>
              </div>
            ) : (
              <ScrollArea className="h-full">
                {id === "repository-analysis" && <RepoAnalysisView data={getArtifactData(id)} />}
                {id === "test-strategy" && <TestStrategyView data={getArtifactData(id)} />}
                {id === "generated-tests" && <GeneratedTestsView data={getArtifactData(id)} />}
                {id === "execution-results" && <ExecutionResultsView data={getArtifactData(id)} />}
                {id === "failure-analysis" && <FailureAnalysisView data={getArtifactData(id)} />}
                {id === "repair-plan" && <RepairPlanView data={getArtifactData(id)} />}
                {id === "cursor-prompt" && <CursorPromptView data={getArtifactData(id)} onExport={onExportPrompt} />}
              </ScrollArea>
            )}
          </TabsContent>
        ))}
      </div>
    </Tabs>
  );
}
