import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    "Content-Type": "application/json",
  },
});

// Projects
export const listProjects = () => api.get("/projects").then((r) => r.data);
export const createProject = (data: { name: string; description?: string }) =>
  api.post("/projects", data).then((r) => r.data);
export const getProject = (id: string) =>
  api.get(`/projects/${id}`).then((r) => r.data);
export const deleteProject = (id: string) => api.delete(`/projects/${id}`);

// Pipelines
export const listPipelines = (projectId?: string) =>
  api
    .get("/pipelines", { params: projectId ? { project_id: projectId } : {} })
    .then((r) => r.data);
export const createPipeline = (data: {
  project_id: string;
  title: string;
  description: string;
}) => api.post("/pipelines", data).then((r) => r.data);
export const getPipeline = (id: string) =>
  api.get(`/pipelines/${id}`).then((r) => r.data);
export const deletePipeline = (id: string) => api.delete(`/pipelines/${id}`);

// Generation
export const getGenerateUrl = (pipelineId: string) =>
  `${API_BASE_URL}/api/v1/pipelines/${pipelineId}/generate`;
export const getStreamUrl = (pipelineId: string) =>
  `${API_BASE_URL}/api/v1/pipelines/${pipelineId}/stream`;
export const getRefineUrl = (pipelineId: string) =>
  `${API_BASE_URL}/api/v1/pipelines/${pipelineId}/refine`;

// Artifacts
export const listArtifacts = (pipelineId: string) =>
  api.get(`/pipelines/${pipelineId}/artifacts`).then((r) => r.data);
export const downloadArtifact = (artifactId: string) =>
  api
    .get(`/artifacts/${artifactId}/download`, { responseType: "blob" })
    .then((r) => r.data);
export const downloadAllArtifacts = (pipelineId: string) =>
  api
    .post(`/pipelines/${pipelineId}/artifacts/download-all`, null, {
      responseType: "blob",
    })
    .then((r) => r.data);
