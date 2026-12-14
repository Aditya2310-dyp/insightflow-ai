
import {
  X,
  BarChart3,
  RefreshCw,
  AlertCircle,
  Database,
  HardDrive,
  Activity,
  Copy,
} from "lucide-react";

import type {
  DatasetProfile as DatasetProfileData,
} from "./types";

type DatasetProfileProps = {
  profile: DatasetProfileData | null;
  loading: boolean;
  error: string;
  onClose: () => void;
};

export default function DatasetProfile({
  profile,
  loading,
  error,
  onClose,
}: DatasetProfileProps) {
  const formatNumber = (value: number | null | undefined): string => {
    if (value === null || value === undefined) return "—";

    return value.toLocaleString(undefined, {
      maximumFractionDigits: 2,
    });
  };

  const formatMemory = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;

    if (bytes < 1024 * 1024) {
      return `${(bytes / 1024).toFixed(2)} KB`;
    }

    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const displayValue = (value: unknown): string => {
    if (value === null || value === undefined) return "—";

    if (typeof value === "object") return JSON.stringify(value);

    return String(value);
  };

  const statistics = [
    {
      label: "Total Rows",
      value: profile?.total_rows,
      icon: Database,
    },
    {
      label: "Total Columns",
      value: profile?.total_columns,
      icon: BarChart3,
    },
    {
      label: "Missing Cells",
      value: profile?.missing_cells,
      icon: AlertCircle,
    },
    {
      label: "Duplicate Rows",
      value: profile?.duplicate_rows,
      icon: Copy,
    },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="flex max-h-[90vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-[#0d1525] shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-purple-500/10 text-purple-400">
              <BarChart3 size={19} />
            </div>

            <div className="min-w-0">
              <h2 className="font-semibold text-slate-100">
                Dataset Profile
              </h2>
              <p className="truncate text-xs text-slate-400">
                {profile?.name || "Loading profile..."}
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white"
            aria-label="Close profile"
          >
            <X size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {loading ? (
            <div className="flex min-h-[300px] items-center justify-center gap-2 text-sm text-slate-400">
              <RefreshCw size={18} className="animate-spin" />
              Generating dataset profile...
            </div>
          ) : error ? (
            <div className="flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400">
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              {error}
            </div>
          ) : profile ? (
            <div className="space-y-6">
              {/* Quality Score */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <p className="text-sm text-slate-400">
                      Overall Data Quality
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      Based on missing values and duplicate rows
                    </p>
                  </div>

                  <p className="text-3xl font-bold text-emerald-400">
                    {formatNumber(profile.quality_score)}%
                  </p>
                </div>

                <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-emerald-500 transition-all"
                    style={{
                      width: `${Math.min(
                        100,
                        Math.max(0, profile.quality_score)
                      )}%`,
                    }}
                  />
                </div>
              </div>

              {/* Overview Statistics */}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {statistics.map((item) => {
                  const Icon = item.icon;

                  return (
                    <div
                      key={item.label}
                      className="rounded-xl border border-slate-800 bg-slate-900/60 p-4"
                    >
                      <div className="flex items-center justify-between">
                        <p className="text-xs text-slate-400">
                          {item.label}
                        </p>
                        <Icon size={17} className="text-blue-400" />
                      </div>

                      <p className="mt-3 text-xl font-semibold text-slate-100">
                        {formatNumber(item.value)}
                      </p>
                    </div>
                  );
                })}
              </div>

              {/* Additional Information */}
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <Database size={15} />
                    Total Cells
                  </div>
                  <p className="mt-2 text-lg font-semibold text-slate-100">
                    {formatNumber(profile.total_cells)}
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <Activity size={15} />
                    Missing Percentage
                  </div>
                  <p className="mt-2 text-lg font-semibold text-slate-100">
                    {formatNumber(profile.missing_percentage)}%
                  </p>
                </div>

                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
                  <div className="flex items-center gap-2 text-xs text-slate-400">
                    <HardDrive size={15} />
                    Memory Usage
                  </div>
                  <p className="mt-2 text-lg font-semibold text-slate-100">
                    {formatMemory(profile.memory_usage_bytes)}
                  </p>
                </div>
              </div>

              {/* Column Profiles */}
              <div className="overflow-hidden rounded-xl border border-slate-800">
                <div className="border-b border-slate-800 px-5 py-4">
                  <h3 className="font-semibold text-slate-100">
                    Column Analysis
                  </h3>
                  <p className="mt-1 text-xs text-slate-400">
                    Statistics and value distribution for each column
                  </p>
                </div>

                <div className="divide-y divide-slate-800">
                  {profile.column_profiles.map((column) => (
                    <div key={column.name} className="p-5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <h4 className="font-medium text-slate-200">
                            {column.name}
                          </h4>
                          <p className="mt-1 text-xs text-slate-500">
                            Type: {column.data_type}
                          </p>
                        </div>

                        <div className="flex flex-wrap gap-2 text-xs">
                          <span className="rounded-md bg-slate-800 px-2 py-1 text-slate-300">
                            {formatNumber(column.unique_count)} unique
                          </span>
                          <span className="rounded-md bg-amber-500/10 px-2 py-1 text-amber-400">
                            {formatNumber(column.missing_count)} missing
                          </span>
                        </div>
                      </div>

                      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                        <div>
                          <p className="text-xs text-slate-500">Missing %</p>
                          <p className="mt-1 text-sm text-slate-200">
                            {formatNumber(column.missing_percentage)}%
                          </p>
                        </div>

                        {column.numeric_statistics && (
                          <>
                            <div>
                              <p className="text-xs text-slate-500">Mean</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.mean
                                )}
                              </p>
                            </div>

                            <div>
                              <p className="text-xs text-slate-500">Median</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.median
                                )}
                              </p>
                            </div>

                            <div>
                              <p className="text-xs text-slate-500">Std Dev</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.std
                                )}
                              </p>
                            </div>

                            <div>
                              <p className="text-xs text-slate-500">Minimum</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.min
                                )}
                              </p>
                            </div>

                            <div>
                              <p className="text-xs text-slate-500">Maximum</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.max
                                )}
                              </p>
                            </div>

                            <div>
                              <p className="text-xs text-slate-500">Q1</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.q1
                                )}
                              </p>
                            </div>

                            <div>
                              <p className="text-xs text-slate-500">Q3</p>
                              <p className="mt-1 text-sm text-slate-200">
                                {formatNumber(
                                  column.numeric_statistics.q3
                                )}
                              </p>
                            </div>
                          </>
                        )}
                      </div>

                      {column.top_values.length > 0 && (
                        <div className="mt-4">
                          <p className="mb-2 text-xs font-medium text-slate-400">
                            Top Values
                          </p>

                          <div className="flex flex-wrap gap-2">
                            {column.top_values.map((item, index) => (
                              <span
                                key={index}
                                className="rounded-md border border-slate-700 bg-slate-800/70 px-2.5 py-1.5 text-xs text-slate-300"
                              >
                                {displayValue(item.value)}
                                <span className="ml-2 text-slate-500">
                                  × {item.count}
                                </span>
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
