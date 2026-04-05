import { NextRequest, NextResponse } from "next/server";
import path from "path";
import fs from "fs";

function resolveBackendData(): string {
  const cwd = process.cwd();
  if (cwd.endsWith("frontend") || cwd.endsWith("frontend/") || cwd.endsWith("frontend\\")) {
    return path.join(cwd, "..", "backend", "data", "runs");
  }
  return path.join(cwd, "backend", "data", "runs");
}

const BACKEND_DATA = resolveBackendData();

export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ runId: string }> }
) {
  const { runId } = await params;
  if (!runId || runId.includes("..")) {
    return NextResponse.json({ error: "Invalid path" }, { status: 400 });
  }
  const logCandidates = [
    path.join(BACKEND_DATA, runId, "execution", "latest_pytest_output.log"),
    path.join(BACKEND_DATA, runId, "iterations", "iteration_1", "pytest_output.log"),
  ];
  for (const logPath of logCandidates) {
    try {
      if (fs.existsSync(logPath)) {
        const content = fs.readFileSync(logPath, "utf-8");
        return new NextResponse(content, {
          headers: { "Content-Type": "text/plain" },
        });
      }
    } catch {
      // try next
    }
  }
  return new NextResponse("Waiting for pipeline to execute tests...", {
    status: 200,
    headers: { "Content-Type": "text/plain" },
  });
}
