"use client";

import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

export function Terminal({ content, className }: { content: string; className?: string }) {
  const isEmpty = !content || content.trim() === "";
  const displayContent = isEmpty
    ? "No execution log yet. Run the pipeline to generate logs."
    : content;

  return (
    <div
      className={cn(
        "flex flex-col rounded-lg border border-border bg-zinc-950 font-mono text-sm",
        className
      )}
    >
      <div className="flex items-center gap-2 border-b border-border px-3 py-2 text-muted-foreground">
        <span className="h-2 w-2 rounded-full bg-red-500" />
        <span className="h-2 w-2 rounded-full bg-yellow-500" />
        <span className="h-2 w-2 rounded-full bg-green-500" />
        <span className="ml-2 text-xs">pytest output</span>
      </div>
      <ScrollArea className="h-[200px] flex-1 p-4">
        <pre
          className={cn(
            "whitespace-pre-wrap break-all",
            isEmpty ? "text-muted-foreground italic" : "text-green-400"
          )}
        >
          {displayContent}
        </pre>
      </ScrollArea>
    </div>
  );
}
