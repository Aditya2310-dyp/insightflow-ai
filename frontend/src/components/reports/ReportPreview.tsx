import type { ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface Summary {
  text: string;
  ai_written: boolean;
  key_findings: string[];
  recommendations: string[];
  question?: string;
  metrics?: { label: string; value: string }[];
  insights?: { title: string; text: string; chart: SavedChart }[];
}

interface Overview {
  total_rows: number;
  total_columns: number;
  columns: { name: string; data_type: string }[];
}

interface Quality {
  quality_score: number;
  missing_cells: number;
  missing_percentage: number;
  duplicate_rows: number;
  column_profiles: {
    name: string;
    missing_count: number;
    missing_percentage: number;
    unique_count: number;
  }[];
}

interface SavedChart {
  id: string;
  title: string;
  chart_type: string;
  x_axis_label?: string;
  y_axis_label?: string;
  data: Record<string, string | number | null>[];
  labels: string[];
  matrix: (number | null)[][];
}

interface Conversation {
  question: string;
  messages: { role: string; content: string }[];
}

type NumericSummary = Record<string, Record<string, number | null>>;

const COLORS = [
  "#3b82f6", "#10b981", "#f59e0b", "#ef4444",
  "#8b5cf6", "#06b6d4", "#ec4899", "#84cc16",
];

const axis = { stroke: "#64748b", fontSize: 11 };

const tooltipStyle = {
  background: "#0D1422",
  border: "1px solid #334155",
  borderRadius: 8,
};

function format(value: number | null | undefined) {
  return value === null || value === undefined
    ? "-"
    : value.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-[#080D18] p-4 md:p-5">
      <h3 className="mb-3 font-semibold text-slate-200">{title}</h3>
      {children}
    </div>
  );
}

function Table({ headers, rows }: { headers: string[]; rows: ReactNode[][] }) {
  return (
    <div className="max-h-80 overflow-auto">
      <table className="w-full text-left text-xs text-slate-400">
        <thead className="sticky top-0 bg-[#080D18] text-slate-300">
          <tr>
            {headers.map((header, index) => (
              <th key={index} className="border-b border-slate-700 px-3 py-2">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="border-b border-slate-800/70">
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="px-3 py-2">{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Bullets({ items }: { items: string[] }) {
  return (
    <ul className="list-disc space-y-2 pl-5 text-sm text-slate-400">
      {items.map((item, index) => (
        <li key={index}>{item}</li>
      ))}
    </ul>
  );
}

function Chart({ chart }: { chart: SavedChart }) {
  if (chart.chart_type === "heatmap") {
    return (
      <Table
        headers={["", ...chart.labels]}
        rows={chart.matrix.map((row, index) => [
          chart.labels[index],
          ...row.map(format),
        ])}
      />
    );
  }

  const data =
    chart.chart_type === "histogram"
      ? chart.data.map((point) => ({
          x: `${format(Number(point.bin_start))} to ${format(Number(point.bin_end))}`,
          y: point.count,
        }))
      : chart.data;

  if (!data?.length) {
    return <p className="text-sm text-slate-500">This chart has no data.</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={260}>
      {chart.chart_type === "pie" ? (
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="label" outerRadius={90}>
            {data.map((_, index) => (
              <Cell key={index} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip contentStyle={tooltipStyle} />
          <Legend />
        </PieChart>
      ) : chart.chart_type === "scatter" ? (
        <ScatterChart>
          <CartesianGrid stroke="#1e293b" />
          <XAxis type="number" dataKey="x" name={chart.x_axis_label} {...axis} />
          <YAxis type="number" dataKey="y" name={chart.y_axis_label} {...axis} />
          <Tooltip contentStyle={tooltipStyle} />
          <Scatter data={data} fill={COLORS[0]} />
        </ScatterChart>
      ) : chart.chart_type === "line" ? (
        <LineChart data={data}>
          <CartesianGrid stroke="#1e293b" />
          <XAxis dataKey="x" {...axis} />
          <YAxis {...axis} />
          <Tooltip contentStyle={tooltipStyle} />
          <Line dataKey="y" name={chart.y_axis_label} stroke={COLORS[0]} />
        </LineChart>
      ) : (
        <BarChart data={data}>
          <CartesianGrid stroke="#1e293b" />
          <XAxis dataKey="x" {...axis} />
          <YAxis {...axis} />
          <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "#1e293b" }} />
          <Bar dataKey="y" name={chart.y_axis_label} fill={COLORS[0]} />
        </BarChart>
      )}
    </ResponsiveContainer>
  );
}

function ReportPreview({ sections }: { sections: Record<string, unknown> }) {
  // Reports created before this update have no summary section.
  const summary = sections.summary as Summary | undefined;
  const overview = sections.overview as Overview | undefined;
  const quality = sections.data_quality as Quality | undefined;
  const charts = sections.visualizations as SavedChart[] | undefined;
  const conversations = sections.ai_analysis as Conversation[] | undefined;
  const eda = sections.exploratory_analysis as
    | { numerical_summary?: NumericSummary }
    | undefined;
  const numeric = Object.entries(eda?.numerical_summary ?? {});

  return (
    <div className="space-y-4">
            {summary && (
        <>
          <Section title="Executive Summary">
            {summary.question && (
              <p className="mb-2 text-sm font-medium text-blue-300">
                {summary.question}
              </p>
            )}
            <p className="whitespace-pre-wrap text-sm leading-6 text-slate-300">
              {summary.text}
            </p>
            {summary.ai_written && (
              <p className="mt-3 text-xs text-slate-500">
                Written by AI from this report's findings. Check it before sharing.
              </p>
            )}
          </Section>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {summary.metrics?.map((metric) => (
              <div key={metric.label} className="rounded-xl border border-slate-800 bg-[#080D18] p-4">
                <p className="text-xs text-slate-500">{metric.label}</p>
                <p className="mt-1 text-2xl font-semibold text-white">{metric.value}</p>
              </div>
            ))}
          </div>

          {summary.insights?.map((insight) => (
            <Section key={insight.title} title={insight.title}>
              <p className="mb-3 text-sm text-slate-400">{insight.text}</p>
              <Chart chart={insight.chart} />
            </Section>
          ))}

          <Section title="Recommendations">
            <Bullets items={summary.recommendations} />
          </Section>

          <h3 className="pt-4 text-sm font-semibold uppercase tracking-wider text-slate-500">
            Appendix: data details
          </h3>

          <Section title="Data Findings">
            <Bullets items={summary.key_findings} />
          </Section>
        </>
      )}

      {overview && (
        <Section title="Dataset Overview">
          <p className="mb-3 text-sm text-slate-400">
            {format(overview.total_rows)} rows, {format(overview.total_columns)} columns
          </p>
          <Table
            headers={["Column", "Data type"]}
            rows={overview.columns.map((c) => [c.name, c.data_type])}
          />
        </Section>
      )}

      {quality && (
        <Section title="Data Quality">
          <div className="mb-4 grid gap-3 sm:grid-cols-4">
            {[
              ["Quality score", `${quality.quality_score} / 100`],
              ["Missing cells", format(quality.missing_cells)],
              ["Missing %", `${quality.missing_percentage}%`],
              ["Duplicate rows", format(quality.duplicate_rows)],
            ].map(([label, value]) => (
              <div key={label} className="rounded-lg border border-slate-800 p-3">
                <p className="text-xs text-slate-500">{label}</p>
                <p className="mt-1 text-lg font-semibold text-white">{value}</p>
              </div>
            ))}
          </div>
          <Table
            headers={["Column", "Missing", "Missing %", "Unique values"]}
            rows={quality.column_profiles.map((c) => [
              c.name,
              format(c.missing_count),
              `${c.missing_percentage}%`,
              format(c.unique_count),
            ])}
          />
        </Section>
      )}

      {numeric.length > 0 && (
        <Section title="Numerical Summary">
          <Table
            headers={["Column", "Mean", "Median", "Min", "Max", "Std dev"]}
            rows={numeric.map(([name, s]) => [
              name,
              format(s.mean),
              format(s.median),
              format(s.minimum),
              format(s.maximum),
              format(s.standard_deviation),
            ])}
          />
        </Section>
      )}

      {charts && (
        <Section title="Visualizations">
          {charts.length === 0 ? (
            <p className="text-sm text-slate-500">
              No saved charts for this dataset. Save a chart on the
              Visualizations page, then generate the report again.
            </p>
          ) : (
            <div className="grid gap-5 lg:grid-cols-2">
              {charts.map((chart) => (
                <div key={chart.id} className="min-w-0">
                  <p className="mb-2 text-sm text-slate-300">{chart.title}</p>
                  <Chart chart={chart} />
                </div>
              ))}
            </div>
          )}
        </Section>
      )}

      {conversations && (
        <Section title="AI Analyst Questions and Answers">
          {conversations.length === 0 ? (
            <p className="text-sm text-slate-500">
              No saved conversations for this dataset.
            </p>
          ) : (
            <div className="max-h-96 space-y-3 overflow-auto">
              {conversations.flatMap((conversation, index) =>
                conversation.messages.map((message, messageIndex) => (
                  <p
                    key={`${index}-${messageIndex}`}
                    className={`whitespace-pre-wrap break-words text-sm ${
                      message.role === "user"
                        ? "font-medium text-blue-300"
                        : "text-slate-400"
                    }`}
                  >
                    {message.role === "user" ? "Q: " : "A: "}
                    {message.content}
                  </p>
                ))
              )}
            </div>
          )}
        </Section>
      )}

      {summary && (
        <Section title="Recommendations">
          <Bullets items={summary.recommendations} />
        </Section>
      )}
    </div>
  );
}

export default ReportPreview;
