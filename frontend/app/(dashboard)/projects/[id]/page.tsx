"use client";
import { useParams } from "next/navigation";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { getProject, listPipelines } from "@/lib/api";
import { Header } from "@/components/layout/Header";
import {
  ArrowLeft,
  PlusCircle,
  Workflow,
  CheckCircle2,
  Clock,
  AlertCircle,
  Loader2,
} from "lucide-react";

const statusConfig: Record<string, { icon: typeof CheckCircle2; color: string }> = {
  completed: { icon: CheckCircle2, color: "text-green-400" },
  pending: { icon: Clock, color: "text-yellow-400" },
  generating: { icon: Loader2, color: "text-blue-400" },
  failed: { icon: AlertCircle, color: "text-red-400" },
};

export default function ProjectDetailPage() {
  const params = useParams();
  const projectId = params.id as string;

  const { data: project } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => getProject(projectId),
  });

  const { data: pipelines, isLoading } = useQuery({
    queryKey: ["pipelines", projectId],
    queryFn: () => listPipelines(projectId),
  });

  return (
    <>
      <Header title={project?.name || "Project"} />
      <div className="p-6">
        <div className="flex items-center gap-3 mb-6">
          <Link
            href="/projects"
            className="text-muted-foreground hover:text-foreground transition"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div className="flex-1">
            <p className="text-muted-foreground text-sm">
              {project?.description || ""}
            </p>
          </div>
          <Link
            href={`/pipeline/new?project=${projectId}`}
            className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-lg text-sm font-medium hover:bg-primary/90 transition"
          >
            <PlusCircle className="h-4 w-4" />
            New Pipeline
          </Link>
        </div>

        {isLoading ? (
          <div className="text-center py-12 text-muted-foreground">
            Loading pipelines...
          </div>
        ) : !pipelines || pipelines.length === 0 ? (
          <div className="text-center py-12">
            <Workflow className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
            <p className="text-muted-foreground mb-4">No pipelines yet</p>
            <Link
              href={`/pipeline/new?project=${projectId}`}
              className="text-primary hover:underline text-sm"
            >
              Create your first pipeline
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {pipelines.map(
              (pipeline: {
                id: string;
                title: string;
                description: string;
                status: string;
                artifact_count: number;
                updated_at: string;
              }) => {
                const config = statusConfig[pipeline.status] || statusConfig.pending;
                const StatusIcon = config.icon;
                return (
                  <Link
                    key={pipeline.id}
                    href={`/pipeline/${pipeline.id}`}
                    className="flex items-center gap-4 p-4 rounded-xl border border-border bg-card hover:border-primary/50 transition group"
                  >
                    <StatusIcon
                      className={`h-5 w-5 ${config.color} ${
                        pipeline.status === "generating" ? "animate-spin" : ""
                      }`}
                    />
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium group-hover:text-primary transition">
                        {pipeline.title}
                      </h3>
                      <p className="text-sm text-muted-foreground truncate">
                        {pipeline.description}
                      </p>
                    </div>
                    <div className="text-right text-xs text-muted-foreground">
                      <p>{pipeline.artifact_count} artifacts</p>
                      <p>{new Date(pipeline.updated_at).toLocaleDateString()}</p>
                    </div>
                  </Link>
                );
              }
            )}
          </div>
        )}
      </div>
    </>
  );
}
