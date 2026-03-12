"use client";
import { useState } from "react";
import { useParams } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getPipeline, listArtifacts, downloadAllArtifacts, getRefineUrl } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import { ArtifactTabs } from "@/components/pipeline/ArtifactTabs";
import { AgentStream } from "@/components/pipeline/AgentStream";
import { useSSE } from "@/hooks/useSSE";
import { useAppStore } from "@/lib/store";
import {
  ArrowLeft,
  Download,
  CheckCircle2,
  Clock,
  AlertCircle,
  Loader2,
  Send,
} from "lucide-react";
import Link from "next/link";

export default function PipelineDetailPage() {
  const params = useParams();
  const pipelineId = params.id as string;
  const [refineInput, setRefineInput] = useState("");
  const { startStream } = useSSE();
  const { isGenerating } = useAppStore();
  const queryClient = useQueryClient();

  const { data: pipeline } = useQuery({
    queryKey: ["pipeline", pipelineId],
    queryFn: () => getPipeline(pipelineId),
    refetchInterval: isGenerating ? 2000 : false,
  });

  const { data: artifactsData } = useQuery({
    queryKey: ["artifacts", pipelineId],
    queryFn: () => listArtifacts(pipelineId),
    refetchInterval: isGenerating ? 3000 : false,
  });

  const artifacts = artifactsData?.artifacts || [];

  const handleDownloadAll = async () => {
    try {
      const blob = await downloadAllArtifacts(pipelineId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${pipeline?.title || "pipeline"}_artifacts.zip`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      // handle error
    }
  };

  const handleRefine = () => {
    if (!refineInput.trim()) return;
    startStream(getRefineUrl(pipelineId), {
      method: "POST",
      body: JSON.stringify({ instruction: refineInput }),
    });
    setRefineInput("");
    setTimeout(() => {
      queryClient.invalidateQueries({ queryKey: ["artifacts", pipelineId] });
      queryClient.invalidateQueries({ queryKey: ["pipeline", pipelineId] });
    }, 5000);
  };

  const statusIcons: Record<string, typeof CheckCircle2> = {
    completed: CheckCircle2,
    pending: Clock,
    generating: Loader2,
    failed: AlertCircle,
  };
  const StatusIcon = statusIcons[pipeline?.status || "pending"] || Clock;
  const statusColors: Record<string, string> = {
    completed: "text-green-400",
    pending: "text-yellow-400",
    generating: "text-blue-400",
    failed: "text-red-400",
  };

  return (
    <>
      <Header title={pipeline?.title || "Pipeline"} />
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Status bar */}
        <div className="flex items-center justify-between px-6 py-3 border-b border-border">
          <div className="flex items-center gap-3">
            <Link
              href={pipeline?.project_id ? `/projects/${pipeline.project_id}` : "/projects"}
              className="text-muted-foreground hover:text-foreground"
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <StatusIcon
              className={`h-4 w-4 ${statusColors[pipeline?.status || "pending"]} ${
                pipeline?.status === "generating" ? "animate-spin" : ""
              }`}
            />
            <span className="text-sm capitalize">{pipeline?.status || "pending"}</span>
          </div>
          {artifacts.length > 0 && (
            <button
              onClick={handleDownloadAll}
              className="inline-flex items-center gap-2 bg-secondary text-foreground px-3 py-1.5 rounded-lg text-sm hover:bg-secondary/80 transition"
            >
              <Download className="h-4 w-4" />
              Download All ZIP
            </button>
          )}
        </div>

        {/* Main content */}
        <div className="flex-1 overflow-auto p-6">
          {isGenerating ? (
            <AgentStream />
          ) : artifacts.length > 0 ? (
            <ArtifactTabs
              artifacts={artifacts}
              dagJson={pipeline?.dag_json}
            />
          ) : (
            <div className="text-center py-12 text-muted-foreground">
              <p>No artifacts yet. Generate this pipeline to see results.</p>
            </div>
          )}
        </div>

        {/* Refine input */}
        {pipeline?.status === "completed" && (
          <div className="border-t border-border px-6 py-4">
            <div className="flex gap-3">
              <input
                type="text"
                value={refineInput}
                onChange={(e) => setRefineInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleRefine()}
                placeholder='Refine: "Add SCD2 to customer table", "Add more DQ checks"...'
                className="flex-1 px-4 py-2 rounded-lg bg-secondary border border-border text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                disabled={isGenerating}
              />
              <button
                onClick={handleRefine}
                disabled={!refineInput.trim() || isGenerating}
                className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-lg text-sm font-medium hover:bg-primary/90 transition disabled:opacity-50"
              >
                <Send className="h-4 w-4" />
                Refine
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
