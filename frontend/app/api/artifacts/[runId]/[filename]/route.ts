import { NextRequest, NextResponse } from "next/server";
import path from "path";
import fs from "fs";

const BACKEND_DATA = path.join(process.cwd(), "..", "backend", "data", "runs");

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
  const candidates: string[] = [
    path.join(base, "artifacts", safeFilename),
    path.join(base, "iterations", "iteration_1", safeFilename),
  ];
  if (safeFilename === "execution_results.json") {
    candidates.push(path.join(base, "execution", "latest_execution.json"));
  }
  for (const filePath of candidates) {
    if (!path.resolve(filePath).startsWith(resolved)) continue;
    try {
      if (fs.existsSync(filePath)) {
        const content = fs.readFileSync(filePath, "utf-8");
        const data = JSON.parse(content);
        return NextResponse.json(data);
      }
    } catch {
      /* try next */
    }
  }
  return NextResponse.json({ error: "Not found" }, { status: 404 });
}
