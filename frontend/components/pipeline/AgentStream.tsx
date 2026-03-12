"use client";
import { useAppStore } from "@/lib/store";
import { CheckCircle2, Loader2, AlertCircle } from "lucide-react";

const STEP_LABELS: Record<string, string> = {
  intent: "Analyzing Pipeline Intent",
  notebook: "Generating PySpark Notebook",
  schema: "Generating Unity Catalog Schema",
  dashboard: "Generating Dashboard Config",
  dq_rules: "Generating Data Quality Rules",
  readme: "Generating Documentation",
  refine: "Refining Pipeline",
};

export function AgentStream() {
  const { isGenerating, generationStep, generationLog, streamContent } =
    useAppStore();

  // Extract completed steps
  const completedSteps = new Set(
    generationLog
      .filter((e) => e.event === "step_complete")
      .map((e) => e.step)
  );
  const errorEvent = generationLog.find((e) => e.event === "error");

  // Determine which steps to show
  const allSteps = Object.keys(STEP_LABELS);
  const activeSteps = allSteps.filter(
    (step) =>
      completedSteps.has(step) ||
      step === generationStep ||
      generationLog.some((e) => e.step === step)
  );

  return (
    <div className="flex-1 overflow-auto space-y-3">
      {activeSteps.length === 0 && isGenerating && (
        <div className="flex items-center gap-3 text-muted-foreground">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span className="text-sm">Starting generation...</span>
        </div>
      )}

      {activeSteps.map((step) => {
        const isComplete = completedSteps.has(step);
        const isActive = step === generationStep && isGenerating;
        const content = streamContent[step] || "";

        return (
          <div
            key={step}
            className="rounded-lg border border-border bg-card overflow-hidden"
          >
            <div className="flex items-center gap-3 px-4 py-3 border-b border-border">
              {isComplete ? (
                <CheckCircle2 className="h-4 w-4 text-green-400" />
              ) : isActive ? (
                <Loader2 className="h-4 w-4 text-blue-400 animate-spin" />
              ) : (
                <div className="h-4 w-4 rounded-full border border-muted-foreground/30" />
              )}
              <span className="text-sm font-medium">
                {STEP_LABELS[step] || step}
              </span>
              {isActive && (
                <span className="text-xs text-blue-400 ml-auto">
                  Streaming...
                </span>
              )}
            </div>
            {(isActive || isComplete) && content && (
              <div className="px-4 py-3 max-h-48 overflow-auto">
                <pre className="text-xs text-muted-foreground font-mono whitespace-pre-wrap break-words">
                  {content.slice(0, 500)}
                  {content.length > 500 && "..."}
                </pre>
              </div>
            )}
          </div>
        );
      })}

      {errorEvent && (
        <div className="flex items-center gap-3 px-4 py-3 rounded-lg bg-red-500/10 border border-red-500/30">
          <AlertCircle className="h-4 w-4 text-red-400" />
          <span className="text-sm text-red-400">{errorEvent.message}</span>
        </div>
      )}

      {!isGenerating && completedSteps.size > 0 && !errorEvent && (
        <div className="flex items-center gap-3 px-4 py-3 rounded-lg bg-green-500/10 border border-green-500/30">
          <CheckCircle2 className="h-4 w-4 text-green-400" />
          <span className="text-sm text-green-400">
            Generation complete! {completedSteps.size} steps finished.
          </span>
        </div>
      )}
    </div>
  );
}
