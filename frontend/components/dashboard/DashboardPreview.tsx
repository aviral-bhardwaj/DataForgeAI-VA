"use client";
import { useMemo } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

interface DashboardPreviewProps {
  content: string;
}

const CHART_COLORS = [
  "#8884d8",
  "#82ca9d",
  "#ffc658",
  "#ff7300",
  "#a855f7",
  "#06b6d4",
];

export function DashboardPreview({ content }: DashboardPreviewProps) {
  const config = useMemo(() => {
    try {
      return JSON.parse(content);
    } catch {
      return null;
    }
  }, [content]);

  if (!config || !config.charts) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        Unable to parse dashboard configuration.
      </div>
    );
  }

  return (
    <div>
      <h2 className="text-lg font-semibold mb-1">{config.dashboard_title}</h2>
      <p className="text-sm text-muted-foreground mb-6">{config.description}</p>

      <div className="grid md:grid-cols-2 gap-6">
        {config.charts.map(
          (chart: {
            id: string;
            type: string;
            title: string;
            description?: string;
            config: {
              xAxis?: { dataKey: string; label?: string };
              yAxis?: { label?: string };
              series: { dataKey: string; name: string; color?: string }[];
            };
            sample_data: Record<string, unknown>[];
          }) => (
            <div
              key={chart.id}
              className="p-4 rounded-xl border border-border bg-card"
            >
              <h3 className="text-sm font-semibold mb-1">{chart.title}</h3>
              {chart.description && (
                <p className="text-xs text-muted-foreground mb-3">
                  {chart.description}
                </p>
              )}
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  {renderChart(chart)}
                </ResponsiveContainer>
              </div>
            </div>
          )
        )}
      </div>
    </div>
  );
}

function renderChart(chart: {
  type: string;
  config: {
    xAxis?: { dataKey: string; label?: string };
    yAxis?: { label?: string };
    series: { dataKey: string; name: string; color?: string }[];
  };
  sample_data: Record<string, unknown>[];
}) {
  const { type, config, sample_data } = chart;
  const xKey = config.xAxis?.dataKey || "name";

  const commonProps = {
    data: sample_data,
    margin: { top: 5, right: 20, left: 10, bottom: 5 },
  };

  switch (type) {
    case "bar":
      return (
        <BarChart {...commonProps}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#e2e8f0",
              fontSize: "12px",
            }}
          />
          <Legend />
          {config.series.map((s, i) => (
            <Bar
              key={s.dataKey}
              dataKey={s.dataKey}
              name={s.name}
              fill={s.color || CHART_COLORS[i]}
              radius={[4, 4, 0, 0]}
            />
          ))}
        </BarChart>
      );

    case "line":
      return (
        <LineChart {...commonProps}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#e2e8f0",
              fontSize: "12px",
            }}
          />
          <Legend />
          {config.series.map((s, i) => (
            <Line
              key={s.dataKey}
              type="monotone"
              dataKey={s.dataKey}
              name={s.name}
              stroke={s.color || CHART_COLORS[i]}
              strokeWidth={2}
              dot={{ r: 4 }}
            />
          ))}
        </LineChart>
      );

    case "area":
      return (
        <AreaChart {...commonProps}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#e2e8f0",
              fontSize: "12px",
            }}
          />
          <Legend />
          {config.series.map((s, i) => (
            <Area
              key={s.dataKey}
              type="monotone"
              dataKey={s.dataKey}
              name={s.name}
              stroke={s.color || CHART_COLORS[i]}
              fill={s.color || CHART_COLORS[i]}
              fillOpacity={0.2}
            />
          ))}
        </AreaChart>
      );

    case "pie":
      return (
        <PieChart>
          <Pie
            data={sample_data}
            dataKey={config.series[0]?.dataKey || "value"}
            nameKey={xKey}
            cx="50%"
            cy="50%"
            outerRadius={80}
          >
            {sample_data.map((_, i) => (
              <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#e2e8f0",
              fontSize: "12px",
            }}
          />
          <Legend />
        </PieChart>
      );

    default:
      return (
        <BarChart {...commonProps}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
          <Tooltip />
          {config.series.map((s, i) => (
            <Bar
              key={s.dataKey}
              dataKey={s.dataKey}
              name={s.name}
              fill={s.color || CHART_COLORS[i]}
            />
          ))}
        </BarChart>
      );
  }
}
