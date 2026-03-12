"use client";
import dynamic from "next/dynamic";

const MonacoEditor = dynamic(() => import("@monaco-editor/react"), {
  ssr: false,
  loading: () => (
    <div className="h-[500px] bg-card rounded-lg border border-border flex items-center justify-center text-muted-foreground text-sm">
      Loading editor...
    </div>
  ),
});

interface CodeViewerProps {
  content: string;
  language: string;
  readOnly?: boolean;
  height?: string;
}

export function CodeViewer({
  content,
  language,
  readOnly = true,
  height = "500px",
}: CodeViewerProps) {
  return (
    <div className="rounded-lg border border-border overflow-hidden">
      <MonacoEditor
        height={height}
        language={language}
        value={content}
        theme="vs-dark"
        options={{
          readOnly,
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: "on",
          scrollBeyondLastLine: false,
          wordWrap: "on",
          automaticLayout: true,
          padding: { top: 16 },
          renderWhitespace: "none",
          folding: true,
          bracketPairColorization: { enabled: true },
        }}
      />
    </div>
  );
}
