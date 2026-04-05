import { NextRequest, NextResponse } from "next/server";
import path from "path";
import fs from "fs";

// Resolve backend data directory - works whether CWD is frontend/ or project root
function resolveBackendData(): string {
  const cwd = process.cwd();
  // If CWD contains "frontend", go up one level
  if (cwd.endsWith("frontend") || cwd.endsWith("frontend/") || cwd.endsWith("frontend\\")) {
    return path.join(cwd, "..", "backend", "data", "runs");
  }
  return path.join(cwd, "backend", "data", "runs");
}

const BACKEND_DATA = resolveBackendData();

export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ runId: string; filename: string }> }
) {
  const { runId, filename } = await params;
  if (!runId || !filename || runId.includes("..") || filename.includes("..")) {
    return NextResponse.json({ error: "Invalid path" }, { status: 400 });
  }
  const safeFilename = filename.replace(/[^a-zA-Z0-9_.-]/g, "");
  const base = path.join(BACKEND_DATA, runId);
  const resolved = path.resolve(BACKEND_DATA);

  // Build candidate paths - check multiple locations where artifacts may be stored
  const candidates: string[] = [
    path.join(base, "artifacts", safeFilename),
    path.join(base, "iterations", "iteration_1", safeFilename),
    path.join(base, safeFilename),
  ];

  // Special handling for execution results
  if (safeFilename === "execution_results.json") {
    candidates.push(path.join(base, "execution", "latest_execution.json"));
  }

  for (const filePath of candidates) {
    if (!path.resolve(filePath).startsWith(resolved)) continue;
    try {
      if (fs.existsSync(filePath)) {
        const content = fs.readFileSync(filePath, "utf-8");
        try {
          const data = JSON.parse(content);
          return NextResponse.json(data);
        } catch {
          // Not valid JSON - return as text
          return new NextResponse(content, {
            headers: { "Content-Type": "text/plain" },
          });
        }
      }
    } catch {
      /* try next */
    }
  }
  return NextResponse.json({ error: "Not found" }, { status: 404 });
}
