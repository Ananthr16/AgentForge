import { NextRequest, NextResponse } from "next/server";
import path from "path";
import fs from "fs";

const BACKEND_DATA = path.join(process.cwd(), "..", "backend", "data", "runs");

export async function GET(
  _req: NextRequest,
  { params }: { params: Promise<{ runId: string }> }
) {
  const { runId } = await params;
  if (!runId || runId.includes("..")) {
    return NextResponse.json({ error: "Invalid path" }, { status: 400 });
  }
  const logPath = path.join(BACKEND_DATA, runId, "execution", "latest_pytest_output.log");
  const iterLogPath = path.join(BACKEND_DATA, runId, "iterations", "iteration_1", "pytest_output.log");
  try {
    if (fs.existsSync(logPath)) {
      const content = fs.readFileSync(logPath, "utf-8");
      return new NextResponse(content, {
        headers: { "Content-Type": "text/plain" },
      });
    }
    if (fs.existsSync(iterLogPath)) {
      const content = fs.readFileSync(iterLogPath, "utf-8");
      return new NextResponse(content, {
        headers: { "Content-Type": "text/plain" },
      });
    }
  } catch {
    // fall through
  }
  return new NextResponse("No execution log yet. Run the pipeline to generate logs.", {
    status: 200,
    headers: { "Content-Type": "text/plain" },
  });
}
