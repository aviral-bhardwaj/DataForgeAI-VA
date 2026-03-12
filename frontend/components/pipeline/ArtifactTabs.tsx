"use client";
import { useState } from "react";
import { Artifact } from "@/lib/store";
import { CodeViewer } from "@/components/editor/CodeViewer";
import { DAGViewer } from "@/components/pipeline/DAGViewer";
import { DashboardPreview } from "@/components/dashboard/DashboardPreview";
import { cn } from "@/lib/utils";
import {
  Workflow,
  Code2,
  Database,
  BarChart3,
  Shield,
  FileText,
  Copy,
  Download,
  Check,
} from "lucide-react";

interface ArtifactTabsProps {
  artifacts: Artifact[];
  dagJson?: { nodes: unknown[]; edges: unknown[] } | null;
}

const TAB_CONFIG = [
  { type: "dag", label: "DAG", icon: Workflow },
  { type: "notebook", label: "Notebook", icon: Code2 },
  { type: "schema", label: "Schema", icon: Database },
  { type: "dashboard", label: "Dashboard", icon: BarChart3 },
  { type: "dq_rules", label: "Data Quality", icon: Shield },
  { type: "readme", label: "Docs", icon: FileText },
];

export function ArtifactTabs({ artifacts, dagJson }: ArtifactTabsProps) {
  const [activeTab, setActiveTab] = useState("dag");
  const [copied, setCopied] = useState(false);

  const getArtifact = (type: string) =>
    artifacts.find((a) => a.artifact_type === type);

  const activeArtifact = getArtifact(activeTab);

  const handleCopy = () => {
    if (activeArtifact) {
      navigator.clipboard.writeText(activeArtifact.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleDownload = () => {
    if (activeArtifact) {
      const blob = new Blob([activeArtifact.content], { type: "text/plain" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = activeArtifact.filename;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  const languageMap: Record<string, string> = {
    python: "python",
    sql: "sql",
    yaml: "yaml",
    json: "json",
    markdown: "markdown",
  };

  return (
    <div className="flex flex-col h-full">
      {/* Tab bar */}
      <div className="flex items-center gap-1 border-b border-border pb-0 mb-0">
        {TAB_CONFIG.map((tab) => {
          const hasContent =
            tab.type === "dag"
              ? !!dagJson
              : !!getArtifact(tab.type);
          if (!hasContent && tab.type !== "dag") return null;

          return (
            <button
              key={tab.type}
              onClick={() => setActiveTab(tab.type)}
              className={cn(
                "inline-flex items-center gap-2 px-4 py-2.5 text-sm font-medium border-b-2 transition -mb-px",
                activeTab === tab.type
                  ? "border-primary text-primary"
                  : "border-transparent text-muted-foreground hover:text-foreground"
              )}
            >
              <tab.icon className="h-4 w-4" />
              {tab.label}
            </button>
          );
        })}

        {/* Actions */}
        {activeArtifact && (
          <div className="ml-auto flex items-center gap-2 pb-2">
            <button
              onClick={handleCopy}
              className="inline-flex items-center gap-1 px-2 py-1 text-xs text-muted-foreground hover:text-foreground transition"
            >
              {copied ? (
                <Check className="h-3 w-3 text-green-400" />
              ) : (
                <Copy className="h-3 w-3" />
              )}
              {copied ? "Copied" : "Copy"}
            </button>
            <button
              onClick={handleDownload}
              className="inline-flex items-center gap-1 px-2 py-1 text-xs text-muted-foreground hover:text-foreground transition"
            >
              <Download className="h-3 w-3" />
              {activeArtifact.filename}
            </button>
          </div>
        )}
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-auto mt-4">
        {activeTab === "dag" && dagJson ? (
          <div className="h-[500px] rounded-lg border border-border overflow-hidden">
            <DAGViewer dagJson={dagJson} />
          </div>
        ) : activeTab === "dashboard" && activeArtifact ? (
          <div className="space-y-6">
            <DashboardPreview content={activeArtifact.content} />
            <div className="border-t border-border pt-4">
              <h3 className="text-sm font-medium mb-2">Raw Configuration</h3>
              <CodeViewer
                content={activeArtifact.content}
                language="json"
              />
            </div>
          </div>
        ) : activeTab === "readme" && activeArtifact ? (
          <div className="prose prose-invert max-w-none">
            <div className="bg-card rounded-lg border border-border p-6">
              <pre className="whitespace-pre-wrap text-sm font-mono text-foreground">
                {activeArtifact.content}
              </pre>
            </div>
          </div>
        ) : activeArtifact ? (
          <CodeViewer
            content={activeArtifact.content}
            language={languageMap[activeArtifact.language || ""] || "text"}
          />
        ) : activeTab === "schema" ? (
          // Show both schema artifacts
          <div className="space-y-4">
            {artifacts
              .filter(
                (a) =>
                  a.artifact_type === "schema" ||
                  a.artifact_type === "schema_meta"
              )
              .map((artifact) => (
                <div key={artifact.id}>
                  <h3 className="text-sm font-medium mb-2">
                    {artifact.filename}
                  </h3>
                  <CodeViewer
                    content={artifact.content}
                    language={
                      languageMap[artifact.language || ""] || "text"
                    }
                  />
                </div>
              ))}
          </div>
        ) : (
          <div className="text-center py-12 text-muted-foreground">
            No content available for this tab.
          </div>
        )}
      </div>
    </div>
  );
}
