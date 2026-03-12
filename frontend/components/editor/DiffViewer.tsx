"use client";
import dynamic from "next/dynamic";

const MonacoDiffEditor = dynamic(
  () => import("@monaco-editor/react").then((mod) => mod.DiffEditor),
  {
    ssr: false,
    loading: () => (
      <div className="h-[500px] bg-card rounded-lg border border-border flex items-center justify-center text-muted-foreground text-sm">
        Loading diff editor...
      </div>
    ),
  }
);

interface DiffViewerProps {
  original: string;
  modified: string;
  language: string;
  height?: string;
}

export function DiffViewer({
  original,
  modified,
  language,
  height = "500px",
}: DiffViewerProps) {
  return (
    <div className="rounded-lg border border-border overflow-hidden">
      <MonacoDiffEditor
        height={height}
        language={language}
        original={original}
        modified={modified}
        theme="vs-dark"
        options={{
          readOnly: true,
          minimap: { enabled: false },
          fontSize: 13,
          scrollBeyondLastLine: false,
          renderSideBySide: true,
          automaticLayout: true,
        }}
      />
    </div>
  );
}
