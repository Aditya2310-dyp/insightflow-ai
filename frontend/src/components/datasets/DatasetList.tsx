
import {
  Database,
  FileSpreadsheet,
  FileText,
  Eye,
  BarChart3,
  RefreshCw,
  Sparkles,
} from "lucide-react";

import type { Dataset } from "./types";

type DatasetListProps = {
  datasets: Dataset[];
  total: number;
  loading: boolean;
  onRefresh: () => void;
  onPreview: (dataset: Dataset) => void;
  onProfile: (dataset: Dataset) => void;
  onClean: (dataset: Dataset) => void;
};

export default function DatasetList({
  datasets,
  total,
  loading,
  onRefresh,
  onPreview,
  onProfile,
  onClean,
}: DatasetListProps) {
  return (
    <div className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60">
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <div>
          <h2 className="flex items-center gap-2 font-semibold text-slate-100">
            <Database size={18} className="text-blue-400" />
            Your Datasets
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            {total} dataset{total !== 1 ? "s" : ""} available
          </p>
        </div>

        <button
          onClick={onRefresh}
          disabled={loading}
          className="rounded-lg border border-slate-700 p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white disabled:opacity-50"
          title="Refresh datasets"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center gap-2 p-10 text-sm text-slate-400">
          <RefreshCw size={17} className="animate-spin" />
          Loading datasets...
        </div>
      ) : datasets.length === 0 ? (
        <div className="flex flex-col items-center justify-center p-10 text-center">
          <Database size={32} className="mb-3 text-slate-600" />
          <p className="text-sm font-medium text-slate-300">
            No datasets uploaded yet
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Upload a CSV or Excel file to get started.
          </p>
        </div>
      ) : (
        <div className="divide-y divide-slate-800">
          {datasets.map((dataset) => {
            const extension = dataset.name.split(".").pop()?.toLowerCase();
            const isExcel = extension === "xlsx";

            return (
              <div
                key={dataset.id}
                className="flex flex-col gap-4 px-5 py-4 transition hover:bg-slate-800/40 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-500/10 text-blue-400">
                    {isExcel ? (
                      <FileSpreadsheet size={19} />
                    ) : (
                      <FileText size={19} />
                    )}
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-200">
                      {dataset.name}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {extension?.toUpperCase() || "FILE"} · ID: {dataset.id}
                    </p>
                  </div>
                </div>

                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  <button
                    onClick={() => onPreview(dataset)}
                    className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-blue-500/50 hover:bg-blue-500/10 hover:text-blue-400"
                  >
                    <Eye size={14} />
                    Preview
                  </button>

                  <button
                    onClick={() => onProfile(dataset)}
                    className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-purple-500/50 hover:bg-purple-500/10 hover:text-purple-400"
                  >
                    <BarChart3 size={14} />
                    Profile
                  </button>

                  <button
                    onClick={() => onClean(dataset)}
                    className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-2 text-xs font-medium text-slate-300 transition hover:border-emerald-500/50 hover:bg-emerald-500/10 hover:text-emerald-400"
                  >
                    <Sparkles size={14} />
                    Clean
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
