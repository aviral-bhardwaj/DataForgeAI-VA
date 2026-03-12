import { create } from "zustand";

export interface Project {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
  pipeline_count: number;
}

export interface Pipeline {
  id: string;
  project_id: string;
  user_id: string;
  title: string;
  description: string;
  status: string;
  pipeline_config: Record<string, unknown> | null;
  dag_json: { nodes: unknown[]; edges: unknown[] } | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  artifact_count: number;
}

export interface Artifact {
  id: string;
  pipeline_id: string;
  artifact_type: string;
  filename: string;
  content: string;
  language: string | null;
  version: number;
  created_at: string;
}

export interface StreamEvent {
  event: string;
  step?: string;
  message?: string;
  content?: string;
  artifact_id?: string;
  pipeline_id?: string;
  artifact_count?: number;
}

interface AppState {
  // Current generation
  isGenerating: boolean;
  generationStep: string;
  generationLog: StreamEvent[];
  streamContent: Record<string, string>;

  // Actions
  setIsGenerating: (v: boolean) => void;
  setGenerationStep: (step: string) => void;
  addGenerationEvent: (event: StreamEvent) => void;
  appendStreamContent: (step: string, content: string) => void;
  resetGeneration: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  isGenerating: false,
  generationStep: "",
  generationLog: [],
  streamContent: {},

  setIsGenerating: (v) => set({ isGenerating: v }),
  setGenerationStep: (step) => set({ generationStep: step }),
  addGenerationEvent: (event) =>
    set((s) => ({ generationLog: [...s.generationLog, event] })),
  appendStreamContent: (step, content) =>
    set((s) => ({
      streamContent: {
        ...s.streamContent,
        [step]: (s.streamContent[step] || "") + content,
      },
    })),
  resetGeneration: () =>
    set({
      isGenerating: false,
      generationStep: "",
      generationLog: [],
      streamContent: {},
    }),
}));
