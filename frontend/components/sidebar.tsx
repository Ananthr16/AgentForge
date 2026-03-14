"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { FolderOpen, Play, FileJson, Settings, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";

const navItems = [
  { href: "/", label: "AgentForge", icon: FolderOpen, match: (p: string) => p === "/" },
  { href: "/", label: "Projects", icon: FolderOpen, match: (p: string) => p === "/" || p.startsWith("/repo/") },
  { href: "/", label: "Runs", icon: Play, match: (p: string) => p.startsWith("/run/") },
  { href: "/", label: "Artifacts", icon: FileJson, match: () => false },
  { href: "/", label: "Settings", icon: Settings, match: () => false },
];

export function Sidebar({
  recentRepos,
  recentRuns,
  onRemoveRepo,
  onRemoveRun,
}: {
  recentRepos?: string[];
  recentRuns?: string[];
  onRemoveRepo?: (repoId: string) => void | Promise<void>;
  onRemoveRun?: (runId: string) => void | Promise<void>;
}) {
  const pathname = usePathname();

  const handleDeleteRepo = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    e.stopPropagation();
    const repoId = e.currentTarget.getAttribute("data-repo-id");
    if (!repoId || !onRemoveRepo) return;
    if (!window.confirm("Delete this project? This will remove the repository and all its artifacts.")) return;
    onRemoveRepo(repoId);
  };

  const handleDeleteRun = (e: React.MouseEvent<HTMLButtonElement>) => {
    e.preventDefault();
    e.stopPropagation();
    const runId = e.currentTarget.getAttribute("data-run-id");
    if (!runId || !onRemoveRun) return;
    if (!window.confirm("Delete this run? This will remove all artifacts and execution history.")) return;
    onRemoveRun(runId);
  };

  return (
    <aside className="flex h-full w-56 flex-col border-r border-border bg-sidebar">
      <Link href="/" className="flex h-12 items-center border-b border-border px-4 font-semibold hover:bg-sidebar-accent/50 transition-colors">
        AgentForge
      </Link>
      <ScrollArea className="flex-1 py-4">
        <nav className="space-y-1 px-2">
          {navItems.map((item) => (
            <Link key={item.label} href={item.href}>
              <Button
                variant="ghost"
                className={cn(
                  "w-full justify-start",
                  item.match(pathname) && "bg-sidebar-accent"
                )}
              >
                <item.icon className="mr-2 h-4 w-4" />
                {item.label}
              </Button>
            </Link>
          ))}
        </nav>
        {recentRepos && recentRepos.length > 0 && (
          <div className="mt-4 px-4">
            <p className="mb-2 text-xs font-medium text-muted-foreground">Recent Projects</p>
            <div className="space-y-1">
              {recentRepos.map((id) => (
                <div key={id} className="flex items-center gap-1">
                  <Link href={`/repo/${id}`} className="flex-1 min-w-0 shrink">
                    <Button variant="ghost" size="sm" className="w-full justify-start text-xs">
                      {id}
                    </Button>
                  </Link>
                  {onRemoveRepo && (
                    <button
                      type="button"
                      data-repo-id={id}
                      onClick={handleDeleteRepo}
                      className="shrink-0 p-1.5 rounded opacity-60 hover:opacity-100 hover:text-destructive transition-colors touch-manipulation"
                      aria-label={`Delete project ${id}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
        {recentRuns && recentRuns.length > 0 && (
          <div className="mt-4 px-4">
            <p className="mb-2 text-xs font-medium text-muted-foreground">Recent Runs</p>
            <div className="space-y-1">
              {recentRuns.map((id) => (
                <div key={id} className="flex items-center gap-1">
                  <Link href={`/run/${id}`} className="flex-1 min-w-0 shrink">
                    <Button variant="ghost" size="sm" className="w-full justify-start text-xs">
                      {id}
                    </Button>
                  </Link>
                  {onRemoveRun && (
                    <button
                      type="button"
                      data-run-id={id}
                      onClick={handleDeleteRun}
                      className="shrink-0 p-1.5 rounded opacity-60 hover:opacity-100 hover:text-destructive transition-colors touch-manipulation"
                      aria-label={`Delete run ${id}`}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </ScrollArea>
    </aside>
  );
}
