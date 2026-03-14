"use client";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ArtifactViewer } from "@/components/artifact-viewer";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Download, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

const TAB_IDS = [
  "repository-analysis",
  "test-strategy",
  "generated-tests",
  "execution-results",
  "failure-analysis",
  "repair-plan",
  "cursor-prompt",
] as const;

type TabId = (typeof TAB_IDS)[number];

const ARTIFACT_MAP: Record<TabId, string> = {
  "repository-analysis": "repo_analysis.json",
  "test-strategy": "test_strategy.json",
  "generated-tests": "generated_tests.json",
  "execution-results": "execution_results.json",
  "failure-analysis": "failure_analysis.json",
  "repair-plan": "repair_plan.json",
  "cursor-prompt": "cursor_prompt.json",
};

const TAB_LABELS: Record<TabId, string> = {
  "repository-analysis": "Repository Analysis",
  "test-strategy": "Test Strategy",
  "generated-tests": "Generated Tests",
  "execution-results": "Execution Results",
  "failure-analysis": "Failure Analysis",
  "repair-plan": "Repair Plan",
  "cursor-prompt": "Cursor Prompt",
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
};

export function WorkspaceTabs({
  runId,
  artifacts,
  memoryOutputs = {},
  loading = false,
  availableTabIds,
  selectedTabId,
  onSelectedTabIdChange,
  onExportPrompt,
}: WorkspaceTabsProps) {
  const getArtifactData = (tabId: TabId): unknown => {
    const filename = ARTIFACT_MAP[tabId];
    if (artifacts[filename] !== undefined) return artifacts[filename];
    if (tabId === "cursor-prompt" && memoryOutputs.cursor_prompt)
      return memoryOutputs.cursor_prompt;
    if (tabId === "repair-plan" && memoryOutputs.repair_plan) return memoryOutputs.repair_plan;
    return undefined;
  };

  const tabIdsToShow = TAB_IDS;
  const activeTabId = tabIdsToShow.includes(selectedTabId as TabId)
    ? selectedTabId
    : tabIdsToShow[0];

  const getDisplayData = (tabId: TabId): unknown => {
    const data = getArtifactData(tabId);
    if (tabId === "generated-tests" && data && typeof data === "object" && "tests" in data) {
      const tests = (data as { tests?: Array<{ file_path?: string; content?: string }> }).tests;
      if (Array.isArray(tests) && tests.length > 0) {
        return tests
          .map((t) => (t.file_path ? `# ${t.file_path}\n\n` : "") + (t.content ?? ""))
          .join("\n\n---\n\n");
      }
    }
    return data;
  };

  const getLanguage = (tabId: TabId): "json" | "python" | "text" => {
    if (tabId === "generated-tests") return "python";
    return "json";
  };

  const cursorPromptContent = getArtifactData("cursor-prompt");
  const promptText =
    typeof cursorPromptContent === "string"
      ? cursorPromptContent
      : cursorPromptContent && typeof cursorPromptContent === "object" && "prompt" in cursorPromptContent
        ? String((cursorPromptContent as { prompt?: string }).prompt ?? JSON.stringify(cursorPromptContent))
        : cursorPromptContent
          ? JSON.stringify(cursorPromptContent, null, 2)
          : "";

  return (
    <Tabs
      value={activeTabId}
      onValueChange={(v) => onSelectedTabIdChange(String(v))}
      className="flex h-full flex-col"
    >
      <TabsList className="w-full justify-start overflow-x-auto border-b border-border rounded-none bg-transparent p-0 h-auto flex-wrap">
        {tabIdsToShow.map((id) => (
          <TabsTrigger
            key={id}
            value={id}
            className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent"
          >
            {TAB_LABELS[id]}
          </TabsTrigger>
        ))}
      </TabsList>
      <ScrollArea className="flex-1">
        {tabIdsToShow.map((id) => (
          <TabsContent key={id} value={id} className="mt-0 h-full min-h-[300px]">
            {loading ? (
              <div className="flex items-center justify-center p-8">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
              </div>
            ) : (
              <div className="relative flex h-full flex-col">
                {id === "cursor-prompt" && promptText && (
                  <div className="absolute right-4 top-4 z-10">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => onExportPrompt?.(promptText)}
                    >
                      <Download className="mr-2 h-4 w-4" />
                      Export
                    </Button>
                  </div>
                )}
                {id === "execution-results" && (() => {
                  const data = getArtifactData(id);
                  if (data && typeof data === "object" && "tests_passed" in data) {
                    const d = data as {
                      tests_passed?: number;
                      tests_failed?: number;
                      tests_errors?: number;
                      summary_line?: string;
                    };
                    return (
                      <div className="border-b border-border bg-muted/30 px-4 py-3">
                        <div className="flex flex-wrap gap-4 text-sm">
                          <span>
                            <strong>Passed:</strong> {d.tests_passed ?? 0}
                          </span>
                          <span>
                            <strong>Failed:</strong> {d.tests_failed ?? 0}
                          </span>
                          <span>
                            <strong>Errors:</strong> {d.tests_errors ?? 0}
                          </span>
                          {d.summary_line && (
                            <span className="text-muted-foreground">{d.summary_line}</span>
                          )}
                        </div>
                      </div>
                    );
                  }
                  return null;
                })()}
                <ArtifactViewer
                  data={getDisplayData(id)}
                  language={getLanguage(id)}
                  className="min-h-[200px] flex-1"
                />
              </div>
            )}
          </TabsContent>
        ))}
      </ScrollArea>
    </Tabs>
  );
}
