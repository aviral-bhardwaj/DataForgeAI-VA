"use client";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  listPipelines,
  createPipeline,
  getPipeline,
  deletePipeline,
  listArtifacts,
} from "@/lib/api";

export function usePipelines(projectId?: string) {
  return useQuery({
    queryKey: ["pipelines", projectId],
    queryFn: () => listPipelines(projectId),
  });
}

export function usePipeline(id: string) {
  return useQuery({
    queryKey: ["pipeline", id],
    queryFn: () => getPipeline(id),
    enabled: !!id,
  });
}

export function useArtifacts(pipelineId: string) {
  return useQuery({
    queryKey: ["artifacts", pipelineId],
    queryFn: () => listArtifacts(pipelineId),
    enabled: !!pipelineId,
  });
}

export function useCreatePipeline() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: createPipeline,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["pipelines"] }),
  });
}

export function useDeletePipeline() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deletePipeline,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["pipelines"] }),
  });
}
