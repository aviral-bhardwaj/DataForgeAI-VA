"use client";
import { useCallback, useMemo } from "react";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  Node,
  Edge,
  Handle,
  Position,
  NodeProps,
} from "reactflow";
import "reactflow/dist/style.css";

interface DAGViewerProps {
  dagJson: { nodes: unknown[]; edges: unknown[] };
}

const NODE_COLORS: Record<string, { bg: string; border: string; text: string }> = {
  source: { bg: "#1e3a5f", border: "#3B82F6", text: "#93c5fd" },
  transform: { bg: "#2d1f54", border: "#8B5CF6", text: "#c4b5fd" },
  target: { bg: "#1a3c34", border: "#10B981", text: "#6ee7b7" },
  dq_check: { bg: "#3d2e1a", border: "#F59E0B", text: "#fcd34d" },
};

function PipelineNode({ data, type }: NodeProps) {
  const colors = NODE_COLORS[type || "source"] || NODE_COLORS.source;

  return (
    <div
      className="rounded-lg px-4 py-3 min-w-[180px] shadow-lg"
      style={{
        backgroundColor: colors.bg,
        border: `2px solid ${colors.border}`,
      }}
    >
      <Handle type="target" position={Position.Left} className="!bg-gray-400" />

      <div className="text-xs font-bold uppercase tracking-wider mb-1" style={{ color: colors.border }}>
        {type?.replace("_", " ")}
      </div>
      <div className="text-sm font-semibold" style={{ color: colors.text }}>
        {data.label}
      </div>
      {data.system && (
        <div className="text-xs text-gray-400 mt-1">{data.system}</div>
      )}
      {data.transformations && data.transformations.length > 0 && (
        <div className="mt-2 space-y-0.5">
          {data.transformations.slice(0, 3).map((t: string, i: number) => (
            <div key={i} className="text-xs text-gray-500 truncate">
              {t}
            </div>
          ))}
        </div>
      )}

      <Handle type="source" position={Position.Right} className="!bg-gray-400" />
    </div>
  );
}

const nodeTypes = {
  source: PipelineNode,
  transform: PipelineNode,
  target: PipelineNode,
  dq_check: PipelineNode,
};

export function DAGViewer({ dagJson }: DAGViewerProps) {
  const nodes = useMemo(
    () =>
      (dagJson.nodes as Node[]).map((n) => ({
        ...n,
        type: n.type || "source",
      })),
    [dagJson.nodes]
  );

  const edges = useMemo(
    () =>
      (dagJson.edges as Edge[]).map((e) => ({
        ...e,
        style: { stroke: "#475569", strokeWidth: 2 },
        animated: e.animated ?? true,
      })),
    [dagJson.edges]
  );

  return (
    <ReactFlow
      nodes={nodes}
      edges={edges}
      nodeTypes={nodeTypes}
      fitView
      fitViewOptions={{ padding: 0.2 }}
      proOptions={{ hideAttribution: true }}
      className="bg-background"
    >
      <Background gap={20} size={1} color="#1e293b" />
      <Controls className="!bg-card !border-border !text-foreground [&>button]:!bg-card [&>button]:!border-border [&>button]:!text-foreground" />
      <MiniMap
        nodeColor={(n) => NODE_COLORS[n.type || "source"]?.border || "#3B82F6"}
        className="!bg-card !border-border"
      />
    </ReactFlow>
  );
}
