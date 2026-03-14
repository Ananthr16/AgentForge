"use client";

import { ScrollArea } from "@/components/ui/scroll-area";
import { Highlight, themes } from "prism-react-renderer";
import { cn } from "@/lib/utils";

type ArtifactViewerProps = {
  data: unknown;
  language?: "json" | "python" | "text";
  className?: string;
};

export function ArtifactViewer({ data, language = "json", className }: ArtifactViewerProps) {
  let content: string;
  if (data === null || data === undefined) {
    content = "";
  } else if (typeof data === "string") {
    content = data;
  } else {
    content = JSON.stringify(data, null, 2);
  }

  const lang = language === "json" ? "json" : language === "python" ? "python" : "text";

  if (!content) {
    return (
      <div className={cn("flex items-center justify-center p-8 text-muted-foreground", className)}>
        No content to display
      </div>
    );
  }

  if (lang !== "text") {
    return (
      <ScrollArea className={cn("h-full", className)}>
        <Highlight theme={themes.vsDark} code={content} language={lang}>
          {({ className: preClass, style, tokens, getLineProps, getTokenProps }) => (
            <pre className={cn(preClass, "overflow-auto p-4 font-mono text-sm")} style={style}>
              {tokens.map((line, i) => (
                <div key={i} {...getLineProps({ line })}>
                  {line.map((token, j) => (
                    <span key={j} {...getTokenProps({ token })} />
                  ))}
                </div>
              ))}
            </pre>
          )}
        </Highlight>
      </ScrollArea>
    );
  }

  return (
    <ScrollArea className={cn("h-full", className)}>
      <pre className="whitespace-pre-wrap break-words p-4 font-mono text-sm">{content}</pre>
    </ScrollArea>
  );
}
