"use client";

import { ScrollArea } from "@/components/ui/scroll-area";
import { Check, Circle, Loader2, X, RotateCcw } from "lucide-react";
import { cn } from "@/lib/utils";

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

const STAGE_LABELS: Record<string, string> = {
  loading_repo_artifacts: "Load Repository",
  building_retrieval_index: "Build Search Index",
  repo_analysis: "Analyze Repository",
  test_strategy: "Plan Test Strategy",
  test_generation: "Generate Tests",
  execution_prepare: "Prepare Workspace",
  execution_run: "Run Tests",
  failure_analysis: "Analyze Failures",
  refinement: "Refine Tests",
  repair_plan: "Create Repair Plan",
  prompt_generation: "Generate Cursor Prompt",
  completed: "Pipeline Complete",
};

const STAGE_DESCRIPTIONS: Record<string, string> = {
  loading_repo_artifacts: "Loading parsed code and metadata",
  building_retrieval_index: "Indexing code for semantic search",
  repo_analysis: "AI analyzing architecture and patterns",
  test_strategy: "Planning which tests to generate",
  test_generation: "Writing pytest test cases",
  execution_prepare: "Setting up isolated test environment",
  execution_run: "Executing pytest in sandbox",
  failure_analysis: "AI diagnosing test failures",
  refinement: "Deciding if more iterations needed",
  repair_plan: "Creating actionable fix list",
  prompt_generation: "Building Cursor-ready prompt",
  completed: "All stages finished successfully",
};

type StageStatus = "pending" | "running" | "completed" | "failed";

export function PipelineMonitor({
  completedStages,
  failedStage,
  currentStatus,
  isRunning = false,
  onRerunFromStage,
}: {
  completedStages: string[];
  failedStage: string | null;
  currentStatus: string;
  isRunning?: boolean;
  onRerunFromStage?: (stage: string) => void;
}) {
  const getStageStatus = (stage: string): StageStatus => {
    if (failedStage === stage) return "failed";
    if (completedStages.includes(stage)) return "completed";
    const isTerminal = currentStatus === "completed" || failedStage !== null;
    if (isTerminal) {
      if (currentStatus === "completed" && stage === "completed") return "completed";
      return "pending";
    }
    if (currentStatus === stage) return "running";
    return "pending";
  };

  const pipelineDone = currentStatus === "completed";
  const completedCount = completedStages.length + (pipelineDone ? 1 : 0);
  const totalStages = STAGES.length;
  const progress = Math.round((completedCount / totalStages) * 100);

  // Re-run is available when pipeline has completed or failed and not currently running
  const canRerun = !isRunning && (pipelineDone || failedStage !== null);

  return (
    <div className="flex h-full flex-col bg-card/30">
      <div className="px-4 py-4">
        <div className="flex items-center justify-between">
          <span className="text-[13px] font-semibold tracking-tight text-foreground/80">Pipeline</span>
          <span className="rounded-full bg-muted/80 px-2 py-0.5 text-[10px] font-bold tabular-nums text-muted-foreground">
            {completedCount}/{totalStages}
          </span>
        </div>
        <div className="mt-3 h-1 w-full overflow-hidden rounded-full bg-muted/60">
          <div
            className={cn(
              "h-full rounded-full transition-all duration-700 ease-out",
              failedStage
                ? "bg-red-500"
                : completedCount === totalStages
                  ? "bg-green-500"
                  : "bg-blue-500"
            )}
            style={{ width: `${progress}%` }}
          />
        </div>
        <p className="mt-1.5 text-[10px] text-muted-foreground/60">{progress}% complete</p>
      </div>
      <ScrollArea className="flex-1">
        <div className="space-y-px px-3 pb-4">
          {STAGES.map((stage, idx) => {
            const status = getStageStatus(stage);
            const rerunnable = canRerun && status === "completed" && stage !== "completed" && onRerunFromStage;
            return (
              <div
                key={stage}
                className={cn(
                  "group flex items-start gap-3 rounded-lg px-2.5 py-2 transition-colors",
                  status === "running" && "bg-blue-500/8",
                  status === "failed" && "bg-red-500/8",
                  rerunnable && "cursor-pointer hover:bg-muted/40"
                )}
                onClick={rerunnable ? () => onRerunFromStage(stage) : undefined}
                title={rerunnable ? `Re-run pipeline from "${STAGE_LABELS[stage]}"` : undefined}
              >
                {/* vertical connector + icon */}
                <div className="relative flex flex-col items-center">
                  {/* connector line above */}
                  {idx > 0 && (
                    <div className={cn(
                      "absolute -top-2 h-2 w-px",
                      status === "completed" || status === "running" ? "bg-blue-500/30" : "bg-border/40"
                    )} />
                  )}
                  {status === "completed" && (
                    <div className="flex h-[18px] w-[18px] items-center justify-center rounded-full bg-green-500/20">
                      {rerunnable ? (
                        <>
                          <Check className="h-2.5 w-2.5 text-green-400 group-hover:hidden" strokeWidth={3} />
                          <RotateCcw className="hidden h-2.5 w-2.5 text-blue-400 group-hover:block" strokeWidth={3} />
                        </>
                      ) : (
                        <Check className="h-2.5 w-2.5 text-green-400" strokeWidth={3} />
                      )}
                    </div>
                  )}
                  {status === "running" && (
                    <div className="flex h-[18px] w-[18px] items-center justify-center rounded-full bg-blue-500/20">
                      <Loader2 className="h-2.5 w-2.5 animate-spin text-blue-400" strokeWidth={3} />
                    </div>
                  )}
                  {status === "failed" && (
                    <div className="flex h-[18px] w-[18px] items-center justify-center rounded-full bg-red-500/20">
                      <X className="h-2.5 w-2.5 text-red-400" strokeWidth={3} />
                    </div>
                  )}
                  {status === "pending" && (
                    <div className="flex h-[18px] w-[18px] items-center justify-center rounded-full bg-muted/40">
                      <Circle className="h-2 w-2 text-muted-foreground/40" strokeWidth={2} />
                    </div>
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <p className={cn(
                    "text-[12px] font-medium leading-[18px]",
                    status === "pending" && "text-muted-foreground/50",
                    status === "completed" && "text-foreground/60",
                    status === "running" && "text-blue-400",
                    status === "failed" && "text-red-400",
                    rerunnable && "group-hover:text-blue-400"
                  )}>
                    {STAGE_LABELS[stage] || stage}
                  </p>
                  {status === "running" && (
                    <p className="mt-0.5 text-[10px] leading-tight text-muted-foreground/60">{STAGE_DESCRIPTIONS[stage]}</p>
                  )}
                  {rerunnable && (
                    <p className="mt-0.5 hidden text-[10px] leading-tight text-blue-400/60 group-hover:block">
                      Click to re-run from here
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </ScrollArea>
    </div>
  );
}
