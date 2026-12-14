
import { X, Eye, RefreshCw, AlertCircle } from "lucide-react";
import type { DatasetPreview as DatasetPreviewData } from "./types";

type DatasetPreviewProps = {
  dataset: DatasetPreviewData | null;
  loading: boolean;
  error: string;
  limit: number;
  onLimitChange: (limit: number) => void;
  onClose: () => void;
};

export default function DatasetPreview({
  dataset,
  loading,
  error,
  limit,
  onLimitChange,
  onClose,
}: DatasetPreviewProps) {
  const displayValue = (value: unknown): string => {
    if (value === null || value === undefined) return "—";

    if (typeof value === "object") {
      return JSON.stringify(value);
    }

    return String(value);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="flex max-h-[90vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-[#0d1525] shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-500/10 text-blue-400">
              <Eye size={19} />
            </div>

            <div className="min-w-0">
              <h2 className="font-semibold text-slate-100">
                Dataset Preview
              </h2>
              <p className="truncate text-xs text-slate-400">
                {dataset?.name || "Loading dataset..."}
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white"
            aria-label="Close preview"
          >
            <X size={20} />
          </button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-3">
          <div className="text-sm text-slate-400">
            {dataset ? (
              <>
                <span className="font-medium text-slate-200">
                  {dataset.total_rows.toLocaleString()}
                </span>{" "}
                total rows
                <span className="mx-2 text-slate-600">·</span>
                <span className="font-medium text-slate-200">
                  {dataset.columns.length}
                </span>{" "}
                columns
              </>
            ) : (
              "Dataset information"
            )}
          </div>

          <div className="flex items-center gap-2">
            <label htmlFor="preview-limit" className="text-xs text-slate-400">
              Rows to display
            </label>

            <select
              id="preview-limit"
              value={limit}
              onChange={(event) => onLimitChange(Number(event.target.value))}
              className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-200 outline-none focus:border-blue-500"
            >
              <option value={5}>5</option>
              <option value={10}>10</option>
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
            </select>
          </div>
        </div>

        <div className="min-h-[250px] flex-1 overflow-auto p-5">
          {loading ? (
            <div className="flex min-h-[250px] items-center justify-center gap-2 text-sm text-slate-400">
              <RefreshCw size={18} className="animate-spin" />
              Loading preview...
            </div>
          ) : error ? (
            <div className="flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              {error}
            </div>
          ) : dataset ? (
            <div className="overflow-x-auto rounded-lg border border-slate-800">
              <table className="w-full border-collapse text-left text-sm">
                <thead className="sticky top-0 bg-slate-900">
                  <tr>
                    <th className="border-b border-r border-slate-800 px-4 py-3 text-xs font-semibold text-slate-400">
                      #
                    </th>

                    {dataset.columns.map((column) => (
                      <th
                        key={column}
                        className="whitespace-nowrap border-b border-r border-slate-800 px-4 py-3 text-xs font-semibold text-slate-300 last:border-r-0"
                      >
                        {column}
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody>
                  {dataset.data.length > 0 ? (
                    dataset.data.map((row, rowIndex) => (
                      <tr
                        key={rowIndex}
                        className="transition hover:bg-slate-800/50"
                      >
                        <td className="border-b border-r border-slate-800 px-4 py-3 text-xs text-slate-500">
                          {rowIndex + 1}
                        </td>

                        {dataset.columns.map((column) => (
                          <td
                            key={column}
                            className="max-w-[250px] truncate border-b border-r border-slate-800 px-4 py-3 text-xs text-slate-300 last:border-r-0"
                            title={displayValue(row[column])}
                          >
                            {displayValue(row[column])}
                          </td>
                        ))}
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td
                        colSpan={dataset.columns.length + 1}
                        className="px-4 py-10 text-center text-sm text-slate-500"
                      >
                        No preview rows available.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          ) : null}
        </div>

        {dataset && !loading && (
          <div className="border-t border-slate-800 px-5 py-3 text-xs text-slate-500">
            Showing {dataset.preview_rows} of{" "}
            {dataset.total_rows.toLocaleString()} rows
          </div>
        )}
      </div>
    </div>
  );
}
