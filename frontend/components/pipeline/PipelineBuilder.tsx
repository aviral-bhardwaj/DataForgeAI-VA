"use client";
import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { createPipeline, listProjects, getGenerateUrl } from "@/lib/api";
import { AgentStream } from "./AgentStream";
import { useSSE } from "@/hooks/useSSE";
import { useAppStore } from "@/lib/store";
import { Sparkles, Play, Loader2 } from "lucide-react";

const EXAMPLE_PROMPTS = [
  "Ingest daily CSV files from S3 (s3://raw-data/sales/) into a Bronze Delta table. Transform to Silver with deduplication, type casting, and total_amount calculation. Schedule daily at 2am.",
  "Build a customer 360 pipeline joining Salesforce customers, order history, and support tickets. Create a Gold table with lifetime_value, total_orders, and customer segmentation using SCD Type 2.",
  "Create a Structured Streaming pipeline from Kafka topic 'transactions', detect anomalies using 5-minute sliding windows, write to silver.payments.transactions and silver.payments.flagged_transactions.",
];

export function PipelineBuilder() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const exampleParam = searchParams.get("example");
  const projectParam = searchParams.get("project");

  const [description, setDescription] = useState(exampleParam || "");
  const [title, setTitle] = useState("");
  const [selectedProject, setSelectedProject] = useState(projectParam || "");
  const [pipelineId, setPipelineId] = useState<string | null>(null);

  const { startStream } = useSSE();
  const { isGenerating } = useAppStore();

  const { data: projectsData } = useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
  });
  const projects = projectsData?.projects || [];

  const handleGenerate = async () => {
    if (!description.trim() || !selectedProject) return;

    try {
      const autoTitle =
        title || description.slice(0, 60) + (description.length > 60 ? "..." : "");
      const pipeline = await createPipeline({
        project_id: selectedProject,
        title: autoTitle,
        description,
      });

      setPipelineId(pipeline.id);

      // Start SSE stream
      startStream(getGenerateUrl(pipeline.id), {
        method: "POST",
        body: JSON.stringify({}),
      });

      // Navigate to pipeline detail after a delay
      setTimeout(() => {
        router.push(`/pipeline/${pipeline.id}`);
      }, 1500);
    } catch (err) {
      console.error("Failed to create pipeline:", err);
    }
  };

  return (
    <div className="flex-1 flex">
      {/* Left: Input Panel */}
      <div className="w-1/2 border-r border-border p-6 flex flex-col">
        <div className="mb-6">
          <h2 className="text-lg font-semibold mb-1">Describe Your Pipeline</h2>
          <p className="text-sm text-muted-foreground">
            Tell us what data pipeline you need in plain English.
          </p>
        </div>

        {/* Project selector */}
        <div className="mb-4">
          <label className="text-sm font-medium mb-1 block">Project</label>
          <select
            value={selectedProject}
            onChange={(e) => setSelectedProject(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary"
          >
            <option value="">Select a project...</option>
            {projects.map((p: { id: string; name: string }) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </div>

        {/* Title (optional) */}
        <div className="mb-4">
          <label className="text-sm font-medium mb-1 block">
            Title <span className="text-muted-foreground">(optional)</span>
          </label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            placeholder="Sales Data Ingestion Pipeline"
          />
        </div>

        {/* Description textarea */}
        <div className="mb-4 flex-1">
          <label className="text-sm font-medium mb-1 block">
            Pipeline Description
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full h-48 px-4 py-3 rounded-lg bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary resize-none font-mono"
            placeholder="Describe your data pipeline in natural language..."
          />
        </div>

        {/* Generate button */}
        <button
          onClick={handleGenerate}
          disabled={!description.trim() || !selectedProject || isGenerating}
          className="w-full inline-flex items-center justify-center gap-2 bg-primary text-primary-foreground py-3 rounded-lg text-sm font-medium hover:bg-primary/90 transition disabled:opacity-50"
        >
          {isGenerating ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Generating...
            </>
          ) : (
            <>
              <Play className="h-4 w-4" />
              Generate Pipeline
            </>
          )}
        </button>

        {/* Example prompts */}
        <div className="mt-6">
          <p className="text-xs text-muted-foreground mb-3">Try an example:</p>
          <div className="space-y-2">
            {EXAMPLE_PROMPTS.map((prompt, i) => (
              <button
                key={i}
                onClick={() => setDescription(prompt)}
                className="block w-full text-left p-3 rounded-lg bg-secondary/50 border border-border text-xs text-muted-foreground hover:border-primary/50 hover:text-foreground transition line-clamp-2"
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Right: Output Panel */}
      <div className="w-1/2 p-6 flex flex-col">
        <div className="flex items-center gap-2 mb-4">
          <Sparkles className="h-5 w-5 text-primary" />
          <h2 className="text-lg font-semibold">Agent Output</h2>
        </div>

        {isGenerating || pipelineId ? (
          <AgentStream />
        ) : (
          <div className="flex-1 flex items-center justify-center text-muted-foreground">
            <div className="text-center">
              <Sparkles className="h-12 w-12 mx-auto mb-4 opacity-30" />
              <p>Describe your pipeline and click Generate</p>
              <p className="text-xs mt-2">
                The AI agent will generate all artifacts in real-time
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
