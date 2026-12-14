
import { useEffect, useMemo, useState, useRef } from "react";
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
  ZAxis,
} from "recharts";

import { getDatasets, getDatasetProfile } from "../../lib/datasets";
import {
  generateVisualization,
  saveVisualization,
  getSavedVisualizations,
  deleteSavedVisualization,
  type ChartType,
  type AggregationType,
  type VisualizationResponse,
  type SavedVisualization,
} from "../../lib/visualizations";

import type {
  Dataset,
  DatasetProfile,
  ColumnProfile,
} from "../datasets/types";

import {
  ChartNoAxesCombined,
  RefreshCw,
  Sparkles,
  AlertCircle,
  Bookmark,
  Trash2,
  FolderOpen,
  Database,
  Layers3,
  Shapes,
  Clock3
} from "lucide-react";

const chartTypes: { value: ChartType; label: string }[] = [
  { value: "bar", label: "Bar Chart" },
  { value: "line", label: "Line Chart" },
  { value: "pie", label: "Pie Chart" },
  { value: "scatter", label: "Scatter Plot" },
  { value: "histogram", label: "Histogram" },
  { value: "heatmap", label: "Correlation Heatmap" },
];

const aggregations: { value: AggregationType; label: string }[] = [
  { value: "sum", label: "Sum" },
  { value: "mean", label: "Average" },
  { value: "median", label: "Median" },
  { value: "count", label: "Count" },
];

const chartColors = [
  "#3B82F6",
  "#8B5CF6",
  "#06B6D4",
  "#10B981",
  "#F59E0B",
  "#EC4899",
  "#F97316",
  "#6366F1",
];

function isNumericColumn(column: ColumnProfile) {
  const type = column.data_type.toLowerCase();

  return (
    type.includes("int") ||
    type.includes("float") ||
    type.includes("double") ||
    type.includes("numeric") ||
    type.includes("number")
  );
}

function VisualizationsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDataset, setSelectedDataset] = useState("");
  const [profile, setProfile] = useState<DatasetProfile | null>(null);

  const [chartType, setChartType] = useState<ChartType>("bar");
  const [xColumn, setXColumn] = useState("");
  const [yColumn, setYColumn] = useState("");
  const [aggregation, setAggregation] =
    useState<AggregationType>("sum");
  const [bins, setBins] = useState(10);
  const [limit, setLimit] = useState(20);

  const [chart, setChart] = useState<VisualizationResponse | null>(null);
  const [loadingDatasets, setLoadingDatasets] = useState(true);
  const [loadingProfile, setLoadingProfile] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [savedVisualizations, setSavedVisualizations] = useState<
  SavedVisualization[]
  >([]);

  const chartDisplayRef = useRef<HTMLElement | null>(null);
  const shouldScrollToChart = useRef(false);

  useEffect(() => {
    if (chart && shouldScrollToChart.current) {
      chartDisplayRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });

      shouldScrollToChart.current = false;
    }
  }, [chart]);

  const [loadingSaved, setLoadingSaved] = useState(true);
  const [savingChart, setSavingChart] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [savedError, setSavedError] = useState("");
  const [savedMessage, setSavedMessage] = useState("");

  useEffect(() => {
    async function loadDatasets() {
      try {
        setLoadingDatasets(true);
        const response = await getDatasets();
        setDatasets(response.datasets);

        if (response.datasets.length > 0) {
          setSelectedDataset(response.datasets[0].id);
        }
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Failed to load datasets."
        );
      } finally {
        setLoadingDatasets(false);
      }
    }

    loadDatasets();
  }, []);

  useEffect(() => {
    if (!selectedDataset) {
      setProfile(null);
      setChart(null);
      return;
    }

    let cancelled = false;

    async function loadProfile() {
      try {
        setLoadingProfile(true);
        setError("");
        

        const result = await getDatasetProfile(selectedDataset);

        if (!cancelled) {
          setProfile(result);

          const columns = result.column_profiles || [];
          const numericColumns = columns.filter(isNumericColumn);

          setXColumn(columns[0]?.name || "");
          setYColumn(
            numericColumns.find((column) => column.name !== columns[0]?.name)
              ?.name || columns.find((column) => column.name !== columns[0]?.name)?.name || ""
          );
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Failed to load dataset columns."
          );
          setProfile(null);
        }
      } finally {
        if (!cancelled) setLoadingProfile(false);
      }
    }

    loadProfile();

    return () => {
      cancelled = true;
    };
  }, [selectedDataset]);

  const columns = profile?.column_profiles || [];

  const numericColumns = useMemo(
    () => columns.filter(isNumericColumn),
    [columns]
  );

  const needsYColumn =
    chartType === "bar" ||
    chartType === "line" ||
    chartType === "scatter";

  const canGenerate =
    !!selectedDataset &&
    !loadingProfile &&
    (chartType === "heatmap" ||
      (!!xColumn && (!needsYColumn || !!yColumn)));

  async function loadSavedCharts() {
  try {
    setLoadingSaved(true);
    setSavedError("");

    const response = await getSavedVisualizations();

    setSavedVisualizations(response.visualizations);
  } catch (err) {
    setSavedError(
      err instanceof Error
        ? err.message
        : "Failed to load saved visualizations."
    );
  } finally {
    setLoadingSaved(false);
  }
}
useEffect(() => {
  loadSavedCharts();
}, []);

async function handleSaveChart() {
  if (!chart) return;

  try {
    setSavingChart(true);
    setSavedError("");
    setSavedMessage("");

    await saveVisualization(chart);

    setSavedMessage("Visualization saved successfully!");

    await loadSavedCharts();
  } catch (err) {
    setSavedError(
      err instanceof Error
        ? err.message
        : "Failed to save visualization."
    );
  } finally {
    setSavingChart(false);
  }
}


function handleOpenSavedChart(saved: SavedVisualization) {
  setSelectedDataset(saved.dataset_id);
  setChartType(saved.chart_type as ChartType);

  shouldScrollToChart.current = true;

  setChart({
    dataset_id: saved.dataset_id,
    dataset_name: saved.dataset_name,
    chart_type: saved.chart_type,
    title: saved.title,
    x_axis_label: saved.x_axis_label,
    y_axis_label: saved.y_axis_label,
    data: saved.data,
    labels: saved.labels,
    matrix: saved.matrix,
  });

  setError("");
  setSavedMessage("");
}


async function handleDeleteSavedChart(id: string) {
  if (!window.confirm("Are you sure you want to delete this saved visualization?")) {
    return;
  }

  try {
    setDeletingId(id);
    setSavedError("");

    await deleteSavedVisualization(id);

    setSavedVisualizations((previous) =>
      previous.filter((item) => item.id !== id)
    );

    setSavedMessage("Visualization deleted successfully!");
  } catch (err) {
    setSavedError(
      err instanceof Error
        ? err.message
        : "Failed to delete visualization."
    );
  } finally {
    setDeletingId(null);
  }
}
  async function handleGenerate() {
    if (!canGenerate) return;

    try {
      setGenerating(true);
      setError("");

      const result = await generateVisualization(selectedDataset, {
        chart_type: chartType,
        x_column: chartType === "heatmap" ? null : xColumn,
        y_column:
          chartType === "bar" ||
          chartType === "line" ||
          chartType === "scatter"
            ? yColumn
            : chartType === "pie"
              ? yColumn || null
              : null,
        aggregation,
        bins,
        limit,
      });

      setChart(result);
    } catch (err) {
      setChart(null);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate visualization."
      );
    } finally {
      setGenerating(false);
    }
  }

  const showNumericX = chartType === "scatter" || chartType === "histogram";

  const xOptions = showNumericX ? numericColumns : columns;

  const chartData =
    chart?.data.map((item) => {
      if (chartType === "histogram") {
        return {
          ...item,
          bin: `${Number(item.bin_start).toFixed(1)} – ${Number(item.bin_end).toFixed(1)}`,
        };
      }

      return item;
    }) || [];

    const visualizationStats = useMemo(() => {
  const total = savedVisualizations.length;

  const chartTypeCounts = chartTypes
    .map((type) => ({
      ...type,
      count: savedVisualizations.filter(
        (item) => item.chart_type === type.value
      ).length,
    }))
    .filter((type) => type.count > 0)
    .sort((a, b) => b.count - a.count);

  const datasetsUsed = new Set(
    savedVisualizations.map((item) => item.dataset_id)
  ).size;

  const latest = [...savedVisualizations].sort(
    (a, b) =>
      new Date(b.created_at).getTime() -
      new Date(a.created_at).getTime()
  )[0] || null;

  return {
    total,
    chartTypesUsed: chartTypeCounts.length,
    datasetsUsed,
    chartTypeCounts,
    latest,
  };
}, [savedVisualizations]);

  return (
    <div className="mx-auto max-w-[1500px] space-y-6 p-5 md:p-8">
      <section>
        <div className="mb-2 flex items-center gap-2">
          <Sparkles size={17} className="text-blue-400" />
          <span className="text-sm font-medium text-blue-400">
            Explore your data visually
          </span>
        </div>

        <h1 className="text-2xl font-bold tracking-tight md:text-3xl">
          Visualization Studio
        </h1>

        <p className="mt-2 text-sm text-slate-400">
          Build interactive charts and discover patterns in your datasets.
        </p>
      </section>
            {/* Visualization Overview */}
      <section className="space-y-5">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-white">
              Visualization Overview
            </h2>
            <p className="mt-1 text-sm text-slate-400">
              A snapshot of your saved charts and visualization activity.
            </p>
          </div>

          <span className="w-fit rounded-full border border-blue-500/20 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-400">
            Live Statistics
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[
            {
              label: "Total Visualizations",
              value: visualizationStats.total,
              icon: ChartNoAxesCombined,
              color: "text-blue-400",
              bg: "bg-blue-500/10",
              description: "Saved charts",
            },
            {
              label: "Chart Types Used",
              value: visualizationStats.chartTypesUsed,
              icon: Shapes,
              color: "text-purple-400",
              bg: "bg-purple-500/10",
              description: "Different chart formats",
            },
            {
              label: "Datasets Visualized",
              value: visualizationStats.datasetsUsed,
              icon: Database,
              color: "text-cyan-400",
              bg: "bg-cyan-500/10",
              description: "Unique datasets",
            },
            {
              label: "Most Used Chart",
              value: visualizationStats.chartTypeCounts[0]?.label || "—",
              icon: Layers3,
              color: "text-emerald-400",
              bg: "bg-emerald-500/10",
              description: "Based on saved charts",
            },
          ].map((stat) => {
            const Icon = stat.icon;

            return (
              <div
                key={stat.label}
                className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 transition hover:border-slate-700"
              >
                <div className="flex items-center justify-between">
                  <div className={`rounded-xl ${stat.bg} p-3`}>
                    <Icon size={21} className={stat.color} />
                  </div>
                </div>

                <p className="mt-5 text-sm text-slate-400">
                  {stat.label}
                </p>

                <h3 className="mt-1 text-2xl font-bold text-white">
                  {stat.value}
                </h3>

                <p className="mt-1 text-xs text-slate-500">
                  {stat.description}
                </p>
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
          {/* Chart Type Distribution */}
          <div className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5">
            <div className="mb-5 flex items-center gap-2">
              <Shapes size={19} className="text-purple-400" />
              <h3 className="font-semibold text-white">
                Chart Type Distribution
              </h3>
            </div>

            {visualizationStats.chartTypeCounts.length === 0 ? (
              <p className="py-6 text-center text-sm text-slate-500">
                Save your first chart to see the distribution.
              </p>
            ) : (
              <div className="space-y-5">
                {visualizationStats.chartTypeCounts.map((item) => {
                  const percentage =
                    (item.count / visualizationStats.total) * 100;

                  return (
                    <div key={item.value}>
                      <div className="mb-2 flex items-center justify-between">
                        <span className="text-sm text-slate-300">
                          {item.label}
                        </span>
                        <span className="text-sm font-medium text-white">
                          {item.count}
                          <span className="ml-2 text-xs text-slate-500">
                            ({percentage.toFixed(0)}%)
                          </span>
                        </span>
                      </div>

                      <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className="h-full rounded-full bg-blue-500 transition-all duration-500"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Latest Visualization */}
          <div className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5">
            <div className="mb-5 flex items-center gap-2">
              <Clock3 size={19} className="text-cyan-400" />
              <h3 className="font-semibold text-white">
                Latest Visualization
              </h3>
            </div>

            {visualizationStats.latest ? (
              <div className="rounded-xl border border-slate-800 bg-[#080D18] p-5">
                <div className="mb-4 flex items-center justify-between gap-3">
                  <span className="rounded-lg bg-blue-500/10 px-3 py-1 text-xs text-blue-400">
                    {chartTypes.find(
                      (type) =>
                        type.value === visualizationStats.latest?.chart_type
                    )?.label || visualizationStats.latest.chart_type}
                  </span>

                  <span className="text-xs text-slate-500">
                    Recently saved
                  </span>
                </div>

                <h4 className="truncate text-lg font-semibold text-white">
                  {visualizationStats.latest.title}
                </h4>

                <p className="mt-2 text-sm text-slate-400">
                  Dataset: {visualizationStats.latest.dataset_name}
                </p>

                <p className="mt-3 text-xs text-slate-500">
                  {new Date(
                    visualizationStats.latest.created_at
                  ).toLocaleString()}
                </p>

                <button
                  onClick={() =>
                    handleOpenSavedChart(visualizationStats.latest!)
                  }
                  className="mt-5 flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-blue-500"
                >
                  <FolderOpen size={16} />
                  Open Visualization
                </button>
              </div>
            ) : (
              <div className="flex min-h-40 flex-col items-center justify-center text-center">
                <ChartNoAxesCombined
                  size={30}
                  className="mb-3 text-slate-600"
                />
                <p className="text-sm text-slate-400">
                  No visualizations saved yet.
                </p>
              </div>
            )}
          </div>
        </div>
      </section>
      {/* Configuration */}
      <section className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-6">
        <div className="mb-5 flex items-center gap-2">
          <ChartNoAxesCombined size={20} className="text-blue-400" />
          <h2 className="font-semibold">Chart Configuration</h2>
        </div>

        {loadingDatasets ? (
          <p className="text-sm text-slate-400">Loading your datasets...</p>
        ) : datasets.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-700 p-8 text-center">
            <ChartNoAxesCombined
              size={32}
              className="mx-auto mb-3 text-slate-500"
            />
            <h3 className="font-semibold">No datasets available</h3>
            <p className="mt-2 text-sm text-slate-400">
              Upload a CSV or Excel dataset before creating a visualization.
            </p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
              <FormField label="Select Dataset">
                <select
                  value={selectedDataset}
                  onChange={(event) => {setSelectedDataset(event.target.value);
                    setChart(null);
                  }}
                  className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-3 py-3 text-sm text-white outline-none focus:border-blue-500 disabled:opacity-50"
                >
                  {datasets.map((dataset) => (
                    <option key={dataset.id} value={dataset.id}>
                      {dataset.name}
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField label="Chart Type">
                <select
                  value={chartType}
                  onChange={(event) => {
                    setChartType(event.target.value as ChartType);
                    setChart(null);
                    setError("");
                  }}
                  className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-3 py-3 text-sm text-white outline-none focus:border-blue-500 disabled:opacity-50"
                >
                  {chartTypes.map((type) => (
                    <option key={type.value} value={type.value}>
                      {type.label}
                    </option>
                  ))}
                </select>
              </FormField>

              {chartType !== "heatmap" && (
                <FormField label={chartType === "pie" ? "Category Column" : "X-Axis Column"}>
                  <select
                    value={xColumn}
                    onChange={(event) => setXColumn(event.target.value)}
                    disabled={loadingProfile || xOptions.length === 0}
                    className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-3 py-3 text-sm text-white outline-none focus:border-blue-500 disabled:opacity-50"
                  >
                    {xOptions.map((column) => (
                      <option key={column.name} value={column.name}>
                        {column.name}
                      </option>
                    ))}
                  </select>
                </FormField>
              )}

              {needsYColumn && (
                <FormField label="Y-Axis Column">
                  <select
                    value={yColumn}
                    onChange={(event) => setYColumn(event.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-3 py-3 text-sm text-white outline-none focus:border-blue-500 disabled:opacity-50"
                    disabled={loadingProfile || columns.length === 0}
                  >
                    {columns
                      .filter((column) => column.name !== xColumn)
                      .map((column) => (
                        <option key={column.name} value={column.name}>
                          {column.name}
                        </option>
                      ))}
                  </select>
                </FormField>
              )}

              {chartType === "pie" && (
                <FormField label="Values (Optional)">
                  <select
                    value={yColumn}
                    onChange={(event) => setYColumn(event.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-3 py-3 text-sm text-white outline-none focus:border-blue-500 disabled:opacity-50"
                  >
                    <option value="">Count rows in each category</option>
                    {numericColumns
                      .filter((column) => column.name !== xColumn)
                      .map((column) => (
                        <option key={column.name} value={column.name}>
                          Sum of {column.name}
                        </option>
                      ))}
                  </select>
                </FormField>
              )}

              {(chartType === "bar" || chartType === "line") && (
                <FormField label="Aggregation">
                  <select
                    value={aggregation}
                    onChange={(event) =>
                      setAggregation(event.target.value as AggregationType)
                    }
                    className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-3 py-3 text-sm text-white outline-none focus:border-blue-500 disabled:opacity-50"
                  >
                    {aggregations.map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </FormField>
              )}

              {chartType === "histogram" && (
                <FormField label={`Number of Bins: ${bins}`}>
                  <input
                    type="range"
                    min="2"
                    max="100"
                    value={bins}
                    onChange={(event) => setBins(Number(event.target.value))}
                    className="w-full accent-blue-500"
                  />
                </FormField>
              )}

              {chartType !== "heatmap" && (
                <FormField label={`Maximum Data Points: ${limit}`}>
                  <input
                    type="range"
                    min="5"
                    max="100"
                    step="5"
                    value={limit}
                    onChange={(event) => setLimit(Number(event.target.value))}
                    className="w-full accent-blue-500"
                  />
                </FormField>
              )}
            </div>

            {loadingProfile && (
              <p className="mt-4 text-sm text-slate-400">
                Loading dataset columns...
              </p>
            )}

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <button
                onClick={handleGenerate}
                disabled={!canGenerate || generating}
                className="flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {generating ? (
                  <RefreshCw size={17} className="animate-spin" />
                ) : (
                  <ChartNoAxesCombined size={17} />
                )}
                {generating ? "Generating..." : "Generate Visualization"}
              </button>
              <button
                onClick={handleSaveChart}
                disabled={savingChart}
                className="flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
              >
                <Bookmark size={17} />
                {savingChart ? "Saving..." : "Save Chart"}
              </button>
              {chart && (
                <button
                  onClick={() => setChart(null)}
                  className="rounded-xl border border-slate-700 px-4 py-3 text-sm text-slate-300 hover:bg-slate-800"
                >
                  Clear Chart
                </button>
              )}
            </div>
          </>
        )}

        {error && (
          <div className="mt-5 flex items-start gap-2 rounded-xl border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
            <AlertCircle size={18} className="mt-0.5 shrink-0" />
            {error}
          </div>
        )}
      </section>

      {/* Chart preview */}
      <section ref={chartDisplayRef} className="min-h-[420px] rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-6">
        {chart ? (
          <>
            <div className="mb-6">
              <h2 className="text-lg font-semibold text-white">
                {chart.title}
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                {chart.dataset_name}
              </p>
            </div>

            {chartType === "heatmap" ? (
              <div className="overflow-x-auto">
                <div
                  className="grid gap-1"
                  style={{
                    gridTemplateColumns: `140px repeat(${chart.labels.length}, minmax(75px, 1fr))`,
                  }}
                >
                  <div />
                  {chart.labels.map((label) => (
                    <div
                      key={label}
                      className="truncate p-2 text-center text-xs text-slate-400"
                      title={label}
                    >
                      {label}
                    </div>
                  ))}

                  {chart.labels.map((rowLabel, rowIndex) => (
                    <div key={rowLabel} className="contents">
                      <div className="flex items-center truncate p-2 text-xs text-slate-300">
                        {rowLabel}
                      </div>
                      {chart.matrix[rowIndex]?.map((value, columnIndex) => {
                        const strength = Math.abs(value ?? 0);
                        const background =
                          value === null
                            ? "rgba(100,116,139,0.15)"
                            : value >= 0
                              ? `rgba(59,130,246,${0.15 + strength * 0.75})`
                              : `rgba(239,68,68,${0.15 + strength * 0.75})`;

                        return (
                          <div
                            key={`${rowIndex}-${columnIndex}`}
                            title={`${rowLabel} / ${chart.labels[columnIndex]}: ${value?.toFixed(3) ?? "N/A"}`}
                            className="flex min-h-14 items-center justify-center rounded-md p-2 text-xs font-semibold text-white"
                            style={{ background }}
                          >
                            {value === null ? "N/A" : value.toFixed(2)}
                          </div>
                        );
                      })}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="h-[360px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  {chartType === "bar" ? (
                    <BarChart data={chartData}>
                      <CartesianGrid stroke="#263244" strokeDasharray="3 3" />
                      <XAxis
                        dataKey="x"
                        stroke="#94A3B8"
                        tick={{ fontSize: 12 }}
                      />
                      <YAxis stroke="#94A3B8" />
                      <Tooltip
                        contentStyle={{
                          background: "#0D1422",
                          border: "1px solid #334155",
                          borderRadius: 10,
                        }}
                      />
                      <Legend />
                      <Bar dataKey="y" name={chart.y_axis_label || "Value"} fill="#3B82F6" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  ) : chartType === "line" ? (
                    <LineChart data={chartData}>
                      <CartesianGrid stroke="#263244" strokeDasharray="3 3" />
                      <XAxis dataKey="x" stroke="#94A3B8" tick={{ fontSize: 12 }} />
                      <YAxis stroke="#94A3B8" />
                      <Tooltip
                        contentStyle={{
                          background: "#0D1422",
                          border: "1px solid #334155",
                          borderRadius: 10,
                        }}
                      />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="y"
                        name={chart.y_axis_label || "Value"}
                        stroke="#3B82F6"
                        strokeWidth={3}
                        dot={{ r: 4 }}
                        activeDot={{ r: 7 }}
                      />
                    </LineChart>
                  ) : chartType === "scatter" ? (
                    <ScatterChart>
                      <CartesianGrid stroke="#263244" strokeDasharray="3 3" />
                      <XAxis
                        type="number"
                        dataKey="x"
                        name={chart.x_axis_label || "X"}
                        stroke="#94A3B8"
                      />
                      <YAxis
                        type="number"
                        dataKey="y"
                        name={chart.y_axis_label || "Y"}
                        stroke="#94A3B8"
                      />
                      <ZAxis range={[60, 60]} />
                      <Tooltip
                        cursor={{ strokeDasharray: "3 3" }}
                        contentStyle={{
                          background: "#0D1422",
                          border: "1px solid #334155",
                          borderRadius: 10,
                        }}
                      />
                      <Scatter data={chartData} fill="#3B82F6" />
                    </ScatterChart>
                  ) : chartType === "pie" ? (
                    <PieChart>
                      <Pie
                        data={chartData}
                        dataKey="value"
                        nameKey="label"
                        cx="50%"
                        cy="50%"
                        outerRadius="75%"
                        innerRadius="35%"
                        paddingAngle={2}
                        label={({ name, percent }) =>
                          `${name}: ${((percent || 0) * 100).toFixed(1)}%`
                        }
                      >
                        {chartData.map((_, index) => (
                          <Cell
                            key={`cell-${index}`}
                            fill={chartColors[index % chartColors.length]}
                          />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{
                          background: "#0D1422",
                          border: "1px solid #334155",
                          borderRadius: 10,
                        }}
                      />
                      <Legend />
                    </PieChart>
                  ) : (
                    <BarChart data={chartData}>
                      <CartesianGrid stroke="#263244" strokeDasharray="3 3" />
                      <XAxis
                        dataKey="bin"
                        stroke="#94A3B8"
                        tick={{ fontSize: 11 }}
                      />
                      <YAxis stroke="#94A3B8" />
                      <Tooltip
                        contentStyle={{
                          background: "#0D1422",
                          border: "1px solid #334155",
                          borderRadius: 10,
                        }}
                      />
                      <Bar dataKey="count" name="Frequency" fill="#8B5CF6" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  )}
                </ResponsiveContainer>
              </div>
            )}
          </>
        ) : (
          <div className="flex min-h-[370px] flex-col items-center justify-center text-center">
            <div className="mb-4 rounded-2xl bg-blue-500/10 p-4">
              <ChartNoAxesCombined size={34} className="text-blue-400" />
            </div>
            <h3 className="text-lg font-semibold text-slate-200">
              Your chart will appear here
            </h3>
            <p className="mt-2 max-w-md text-sm text-slate-500">
              Select a dataset, choose a chart type, configure your columns,
              and click Generate Visualization.
            </p>
          </div>
        )}
      </section>

{/* Saved Visualizations */}
<section className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-6">
  <div className="mb-5 flex items-center justify-between">
    <div>
      <div className="flex items-center gap-2">
        <FolderOpen size={20} className="text-blue-400" />
        <div className="flex items-center gap-3">
          <h2 className="font-semibold text-white">
            Saved Visualizations
          </h2>

          <span className="rounded-full bg-blue-500/10 px-2.5 py-1 text-xs font-semibold text-blue-400">
            {savedVisualizations.length}
          </span>
        </div>
      </div>

      <p className="mt-1 text-sm text-slate-400">
        Access and manage your previously saved charts.
      </p>
    </div>

    <button
      onClick={loadSavedCharts}
      disabled={loadingSaved}
      className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800 disabled:opacity-50"
      title="Refresh saved visualizations"
    >
      <RefreshCw
        size={17}
        className={loadingSaved ? "animate-spin" : ""}
      />
    </button>
  </div>

  {savedMessage && (
    <p className="mb-4 text-sm text-emerald-400">
      {savedMessage}
    </p>
  )}

  {savedError && (
    <p className="mb-4 text-sm text-red-400">
      {savedError}
    </p>
  )}

  {loadingSaved ? (
    <p className="text-sm text-slate-400">
      Loading saved visualizations...
    </p>
  ) : savedVisualizations.length === 0 ? (
    <div className="rounded-xl border border-dashed border-slate-700 p-8 text-center">
      <Bookmark size={30} className="mx-auto mb-3 text-slate-500" />

      <h3 className="font-medium text-slate-200">
        No saved visualizations yet
      </h3>

      <p className="mt-2 text-sm text-slate-500">
        Generate a chart and click Save Chart to keep it here.
      </p>
    </div>
  ) : (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
      {savedVisualizations.map((saved) => (
        <div
          key={saved.id}
          className="rounded-xl border border-slate-800 bg-[#080D18] p-4"
        >
          <div className="mb-3 flex items-start justify-between gap-3">
            <div className="min-w-0">
              <h3 className="truncate font-semibold text-white">
                {saved.title}
              </h3>

              <p className="mt-1 text-xs text-slate-400">
                {saved.dataset_name}
              </p>
            </div>

            <span className="shrink-0 rounded-lg bg-blue-500/10 px-2 py-1 text-xs text-blue-400">
              {saved.chart_type}
            </span>
          </div>

          <p className="mb-4 text-xs text-slate-500">
            Saved: {new Date(saved.created_at).toLocaleString()}
          </p>

          <div className="flex gap-2">
            <button
              onClick={() => handleOpenSavedChart(saved)}
              className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-500"
            >
              <FolderOpen size={15} />
              Open
            </button>

            <button
              onClick={() => handleDeleteSavedChart(saved.id)}
              disabled={deletingId === saved.id}
              className="rounded-lg border border-red-500/30 px-3 py-2 text-red-400 hover:bg-red-500/10 disabled:opacity-50"
              title="Delete visualization"
            >
              <Trash2 size={16} />
            </button>
          </div>
        </div>
      ))}
    </div>
  )}
</section>

    </div>
  );
}

function FormField({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <label className="block min-w-0">
      <span className="mb-2 block text-sm font-medium text-slate-300">
        {label}
      </span>
      {children}
    </label>
  );
}

export default VisualizationsPage;
