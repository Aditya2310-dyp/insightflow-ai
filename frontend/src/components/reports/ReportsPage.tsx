
import { useEffect, useState } from "react";
import {
  FileText,
  Plus,
  Download,
  Trash2,
  Eye,
  RefreshCw,
  Database,
  Loader2,
  X,
  CheckCircle2,
} from "lucide-react";

import ReportPreview from "./ReportPreview";
import { getDatasets } from "../../lib/datasets";
import type { Dataset } from "../datasets/types";

import {
  generateReport,
  getReports,
  getReport,
  deleteReport,
  downloadReport,
} from "../../lib/reports";

import type {
  ReportSummary,
  ReportDetail,
  ReportRequest,
} from "../../lib/reports";

const initialOptions = {
  include_overview: true,
  include_data_quality: true,
  include_visualizations: true,
  include_ai_analysis: true,
  include_ai_summary: true,
};

function ReportsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [reports, setReports] = useState<ReportSummary[]>([]);

  const [selectedDataset, setSelectedDataset] = useState("");
  const [title, setTitle] = useState("");
  const [question, setQuestion] = useState("");

  const [options, setOptions] = useState(initialOptions);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [selectedReport, setSelectedReport] =
    useState<ReportDetail | null>(null);

  const [previewLoading, setPreviewLoading] = useState(false);
  const [downloading, setDownloading] = useState("");

  async function loadPageData() {
    try {
      setLoading(true);
      setError("");

      const [datasetResponse, reportResponse] = await Promise.all([
        getDatasets(),
        getReports(),
      ]);

      setDatasets(datasetResponse.datasets);
      setReports(reportResponse.reports);

      if (
        datasetResponse.datasets.length > 0 &&
        !selectedDataset
      ) {
        setSelectedDataset(datasetResponse.datasets[0].id);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load Reports."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadPageData();
  }, []);

  async function handleGenerateReport() {
    if (!selectedDataset) {
      setError("Please select a dataset.");
      return;
    }

    if (title.trim().length < 3) {
      setError("Report title must contain at least 3 characters.");
      return;
    }

    const request: ReportRequest = {
      dataset_id: selectedDataset,
      title: title.trim(),
      question: question.trim(),
      ...options,
    };

    try {
      setGenerating(true);
      setError("");
      setSuccess("");

      const created = await generateReport(request);

      setSuccess("Report generated successfully!");
      setTitle("");

      await loadPageData();
      await handleOpenReport(created.id);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Report generation failed."
      );
    } finally {
      setGenerating(false);
    }
  }

  async function handleOpenReport(reportId: string) {
    try {
      setPreviewLoading(true);
      setError("");

      const report = await getReport(reportId);
      setSelectedReport(report);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not open report."
      );
    } finally {
      setPreviewLoading(false);
    }
  }

  async function handleDeleteReport(reportId: string) {
    if (!window.confirm("Delete this report permanently?")) {
      return;
    }

    try {
      setError("");
      await deleteReport(reportId);

      setReports((previous) =>
        previous.filter((report) => report.id !== reportId)
      );

      if (selectedReport?.id === reportId) {
        setSelectedReport(null);
      }

      setSuccess("Report deleted successfully.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not delete report."
      );
    }
  }

  async function handleDownload(
    reportId: string,
    format: "pdf" | "xlsx"
  ) {
    try {
      setDownloading(`${reportId}-${format}`);
      setError("");

      await downloadReport(reportId, format);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Download failed."
      );
    } finally {
      setDownloading("");
    }
  }

  function toggleOption(key: keyof typeof options) {
    setOptions((previous) => ({
      ...previous,
      [key]: !previous[key],
    }));
  }

  return (
    <div className="mx-auto max-w-[1500px] space-y-7 p-5 md:p-8">

      {/* Header */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-blue-400">
            <FileText size={19} />
            <span className="text-sm font-medium">
              Automated reporting
            </span>
          </div>

          <h1 className="text-2xl font-bold text-white md:text-3xl">
            Reports
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Generate, manage, and export reports from your datasets.
          </p>
        </div>

        <button
          onClick={loadPageData}
          disabled={loading}
          className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 px-4 py-3 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </section>

      {/* Notifications */}
      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {success && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-400">
          <CheckCircle2 size={17} />
          {success}
        </div>
      )}

      {/* Report generator */}
      <section className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-7">
        <div className="mb-6 flex items-center gap-3">
          <div className="rounded-xl bg-blue-500/10 p-3">
            <Plus size={21} className="text-blue-400" />
          </div>

          <div>
            <h2 className="font-semibold text-white">
              Generate New Report
            </h2>
            <p className="text-sm text-slate-500">
              Configure the contents of your report.
            </p>
          </div>
        </div>

        {loading ? (
          <p className="py-8 text-center text-slate-400">
            Loading datasets...
          </p>
        ) : datasets.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-700 p-8 text-center">
            <Database
              size={30}
              className="mx-auto mb-3 text-slate-500"
            />
            <p className="font-medium text-slate-200">
              No datasets available
            </p>
            <p className="mt-2 text-sm text-slate-500">
              Upload a dataset before generating a report.
            </p>
          </div>
        ) : (
          <>
            <div className="grid gap-5 md:grid-cols-2">

              <div>
                <label className="mb-2 block text-sm font-medium text-slate-300">
                  Select Dataset
                </label>

                <select
                  value={selectedDataset}
                  onChange={(event) =>
                    setSelectedDataset(event.target.value)
                  }
                  className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-4 py-3 text-sm text-white outline-none focus:border-blue-500"
                >
                  {datasets.map((dataset) => (
                    <option key={dataset.id} value={dataset.id}>
                      {dataset.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-slate-300">
                  Report Title
                </label>

                <input
                  value={title}
                  onChange={(event) =>
                    setTitle(event.target.value)
                  }
                  placeholder="e.g. Car Dataset Analysis Report"
                  maxLength={100}
                  className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-4 py-3 text-sm text-white outline-none placeholder:text-slate-600 focus:border-blue-500"
                />
              </div>
            </div>
                        <div className="mt-5">
              <label className="mb-2 block text-sm font-medium text-slate-300">
                What do you want to find out? (optional)
              </label>

              <textarea
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="e.g. Which region has the lowest sales?"
                maxLength={300}
                rows={2}
                className="w-full rounded-xl border border-slate-700 bg-[#080D18] px-4 py-3 text-sm text-white outline-none placeholder:text-slate-600 focus:border-blue-500"
              />
            </div>
            <div className="mt-7">
              <h3 className="mb-4 text-sm font-semibold text-white">
                Report Sections
              </h3>

              <div className="grid gap-3 sm:grid-cols-2">

                {([
                  ["include_overview", "Dataset Overview", "Rows, columns, and data types"],
                  ["include_data_quality", "Data Quality", "Missing values, duplicates, quality score"],
                  ["include_visualizations", "Visualizations", "Your saved charts"],
                  ["include_ai_analysis", "AI Analysis", "Saved AI conversations"],
                  ["include_ai_summary", "AI-Written Summary", "Sends findings and column names to Groq"],
                ] as const).map(([key, label, description]) => (
                  <label
                    key={key}
                    className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-800 bg-[#080D18] p-4 transition hover:border-slate-600"
                  >
                    <input
                      type="checkbox"
                      checked={options[key]}
                      onChange={() => toggleOption(key)}
                      className="mt-1 h-4 w-4 accent-blue-500"
                    />

                    <div>
                      <p className="text-sm font-medium text-slate-200">
                        {label}
                      </p>
                      <p className="mt-1 text-xs text-slate-500">
                        {description}
                      </p>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            <button
              onClick={handleGenerateReport}
              disabled={generating}
              className="mt-7 flex items-center justify-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {generating ? (
                <>
                  <Loader2 size={18} className="animate-spin" />
                  Generating Report...
                </>
              ) : (
                <>
                  <FileText size={18} />
                  Generate Report
                </>
              )}
            </button>
          </>
        )}
      </section>

      {/* Report preview */}
      {(selectedReport || previewLoading) && (
        <section className="rounded-2xl border border-blue-500/30 bg-[#0D1422] p-5 md:p-7">
          <div className="mb-5 flex items-center justify-between gap-3">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-blue-400">
                Report Preview
              </p>

              <h2 className="mt-1 text-lg font-semibold text-white">
                {selectedReport?.title || "Loading report..."}
              </h2>
            </div>

            <button
              onClick={() => setSelectedReport(null)}
              className="rounded-lg p-2 text-slate-400 hover:bg-slate-800"
            >
              <X size={19} />
            </button>
          </div>

          {previewLoading ? (
            <div className="flex justify-center py-10">
              <Loader2 className="animate-spin text-blue-400" />
            </div>
          ) : selectedReport ? (
            <>
              <p className="mb-5 text-sm text-slate-400">
                Dataset: {selectedReport.dataset_name}
              </p>

              <ReportPreview sections={selectedReport.sections} />

              <div className="mt-6 flex flex-wrap gap-3">
                <button
                  onClick={() =>
                    handleDownload(selectedReport.id, "pdf")
                  }
                  disabled={downloading !== ""}
                  className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-500 disabled:opacity-50"
                >
                  <Download size={17} />
                  Download PDF
                </button>

                <button
                  onClick={() =>
                    handleDownload(selectedReport.id, "xlsx")
                  }
                  disabled={downloading !== ""}
                  className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-50"
                >
                  <Download size={17} />
                  Download Excel
                </button>
              </div>
            </>
          ) : null}
        </section>
      )}

      {/* Report history */}
      <section className="rounded-2xl border border-slate-800 bg-[#0D1422] p-5 md:p-7">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="font-semibold text-white">
              Report History
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Your previously generated reports.
            </p>
          </div>

          <span className="rounded-lg bg-blue-500/10 px-3 py-1.5 text-sm font-medium text-blue-400">
            {reports.length} Reports
          </span>
        </div>

        {loading ? (
          <p className="py-8 text-center text-sm text-slate-400">
            Loading reports...
          </p>
        ) : reports.length === 0 ? (
          <div className="py-12 text-center">
            <FileText
              size={34}
              className="mx-auto mb-3 text-slate-600"
            />
            <p className="font-medium text-slate-300">
              No reports generated yet
            </p>
            <p className="mt-2 text-sm text-slate-500">
              Your generated reports will appear here.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {reports.map((report) => (
              <div
                key={report.id}
                className="flex flex-col justify-between gap-4 rounded-xl border border-slate-800 p-4 transition hover:border-slate-700 sm:flex-row sm:items-center"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="rounded-xl bg-blue-500/10 p-3">
                    <FileText
                      size={21}
                      className="text-blue-400"
                    />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-slate-200">
                      {report.title}
                    </p>

                    <p className="mt-1 truncate text-xs text-slate-500">
                      {report.dataset_name}
                    </p>

                    <p className="mt-1 text-xs text-slate-600">
                      {new Date(report.created_at).toLocaleString()}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => handleOpenReport(report.id)}
                    className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800"
                  >
                    <Eye size={15} />
                    Open
                  </button>

                  <button
                    onClick={() =>
                      handleDownload(report.id, "pdf")
                    }
                    disabled={downloading !== ""}
                    className="rounded-lg border border-slate-700 p-2 text-slate-400 hover:bg-slate-800 disabled:opacity-50"
                    title="Download PDF"
                  >
                    <Download size={16} />
                  </button>

                  <button
                    onClick={() => handleDeleteReport(report.id)}
                    className="rounded-lg border border-slate-700 p-2 text-red-400 hover:bg-red-500/10"
                    title="Delete report"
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

export default ReportsPage;
