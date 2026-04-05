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
        "flex flex-col rounded-lg border border-border/50 bg-[#0d1117] font-mono text-sm",
        className
      )}
    >
      <div className="flex items-center gap-2 border-b border-white/5 px-4 py-2">
        <span className="h-[10px] w-[10px] rounded-full bg-[#ff5f57]" />
        <span className="h-[10px] w-[10px] rounded-full bg-[#febc2e]" />
        <span className="h-[10px] w-[10px] rounded-full bg-[#28c840]" />
        <span className="ml-3 text-[11px] font-medium text-white/30">pytest output</span>
      </div>
      <ScrollArea className="h-[160px] flex-1 p-4">
        <pre
          className={cn(
            "whitespace-pre-wrap break-all text-[12px] leading-[1.65]",
            isEmpty ? "text-white/25 italic" : "text-[#7ee787]"
          )}
        >
          {displayContent}
        </pre>
      </ScrollArea>
    </div>
  );
}
