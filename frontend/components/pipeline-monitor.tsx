"use client";

import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Check, Circle, Loader2, X } from "lucide-react";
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

type StageStatus = "pending" | "running" | "completed" | "failed";

export function PipelineMonitor({
  completedStages,
  failedStage,
  currentStatus,
}: {
  completedStages: string[];
  failedStage: string | null;
  currentStatus: string;
}) {
  const getStageStatus = (stage: string): StageStatus => {
    if (failedStage === stage) return "failed";
    if (completedStages.includes(stage)) return "completed";
    // Terminal states: run finished or failed — no stage should show as running
    const isTerminal = currentStatus === "completed" || failedStage !== null;
    if (isTerminal) {
      if (currentStatus === "completed" && stage === "completed") return "completed";
      return "pending";
    }
    if (currentStatus === stage) return "running";
    return "pending";
  };

  return (
    <div className="flex h-full flex-col border-l border-border bg-sidebar">
      <div className="flex h-12 items-center border-b border-border px-4 font-semibold">
        Pipeline Monitor
      </div>
      <ScrollArea className="flex-1 py-4">
        <div className="space-y-1 px-2">
          {STAGES.map((stage) => {
            const status = getStageStatus(stage);
            return (
              <div
                key={stage}
                className={cn(
                  "flex items-center gap-2 rounded-md px-2 py-1.5 text-sm",
                  status === "running" && "bg-sidebar-accent"
                )}
              >
                {status === "completed" && (
                  <Check className="h-4 w-4 shrink-0 text-green-500" />
                )}
                {status === "running" && (
                  <Loader2 className="h-4 w-4 shrink-0 animate-spin text-primary" />
                )}
                {status === "failed" && <X className="h-4 w-4 shrink-0 text-destructive" />}
                {status === "pending" && (
                  <Circle className="h-4 w-4 shrink-0 text-muted-foreground" />
                )}
                <span className="flex-1 truncate">{stage.replace(/_/g, " ")}</span>
                <Badge
                  variant={status === "failed" ? "destructive" : "secondary"}
                  className="text-xs"
                >
                  {status}
                </Badge>
              </div>
            );
          })}
        </div>
      </ScrollArea>
    </div>
  );
}
