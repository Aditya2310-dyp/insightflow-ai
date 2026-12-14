
import { useCallback, useEffect, useState } from "react";
import {
  Database,
  RefreshCw,
  AlertCircle,
} from "lucide-react";

import DatasetUpload from "./DatasetUpload";
import DatasetList from "./DatasetList";
import DatasetPreview from "./DatasetPreview";
import DatasetProfile from "./DatasetProfile";
import DatasetCleaning from "./DatasetCleaning";

import {
  getDatasets,
  getDatasetPreview,
  getDatasetProfile,
} from "../../lib/datasets";

import type {
  Dataset,
  UploadResponse,
  DatasetPreview as DatasetPreviewData,
  DatasetProfile as DatasetProfileData,
  DatasetCleaningResponse,
} from "./types";

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");

  const [selectedPreview, setSelectedPreview] =
    useState<DatasetPreviewData | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState("");
  const [previewLimit, setPreviewLimit] = useState(10);
  const [previewSource, setPreviewSource] = useState<Dataset | null>(null);

  const [selectedProfile, setSelectedProfile] =
    useState<DatasetProfileData | null>(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [profileError, setProfileError] = useState("");

  const [selectedCleaningDataset, setSelectedCleaningDataset] =
    useState<Dataset | null>(null);
  const [cleaningColumns, setCleaningColumns] = useState<string[]>([]);
  const [cleaningColumnsLoading, setCleaningColumnsLoading] = useState(false);
  const [cleaningError, setCleaningError] = useState("");
  const [cleaningResult, setCleaningResult] =
    useState<DatasetCleaningResponse | null>(null);

  const loadDatasets = useCallback(async () => {
    try {
      setLoading(true);
      setPageError("");

      const result = await getDatasets(100);

      setDatasets(result.datasets);
      setTotal(result.total);
    } catch (error) {
      setPageError(
        error instanceof Error ? error.message : "Unable to load datasets."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDatasets();
  }, [loadDatasets]);

  const handleUploadSuccess = (_result: UploadResponse) => {
    void loadDatasets();
  };

  const previewDataset = async (
    dataset: Dataset,
    limit: number = previewLimit
  ) => {
    setPreviewSource(dataset);
    setSelectedPreview(null);
    setPreviewError("");
    setPreviewLoading(true);
    setPreviewLimit(limit);

    try {
      const result = await getDatasetPreview(dataset.id, limit);
      setSelectedPreview(result);
    } catch (error) {
      setPreviewError(
        error instanceof Error
          ? error.message
          : "Unable to load dataset preview."
      );
    } finally {
      setPreviewLoading(false);
    }
  };

  const handlePreviewLimitChange = (limit: number) => {
    setPreviewLimit(limit);

    if (previewSource) {
      void previewDataset(previewSource, limit);
    }
  };

  const closePreview = () => {
    setSelectedPreview(null);
    setPreviewSource(null);
    setPreviewError("");
  };

  const fetchProfile = async (dataset: Dataset) => {
    setSelectedProfile(null);
    setProfileError("");
    setProfileLoading(true);

    try {
      const result = await getDatasetProfile(dataset.id);
      setSelectedProfile(result);
    } catch (error) {
      setProfileError(
        error instanceof Error
          ? error.message
          : "Unable to generate dataset profile."
      );
    } finally {
      setProfileLoading(false);
    }
  };

  const closeProfile = () => {
    setSelectedProfile(null);
    setProfileError("");
  };

  const openCleaning = async (dataset: Dataset) => {
    setSelectedCleaningDataset(dataset);
    setCleaningColumns([]);
    setCleaningError("");
    setCleaningResult(null);
    setCleaningColumnsLoading(true);

    try {
      const result = await getDatasetPreview(dataset.id, 1);
      setCleaningColumns(result.columns);
    } catch (error) {
      setCleaningError(
        error instanceof Error
          ? error.message
          : "Unable to load dataset columns."
      );
    } finally {
      setCleaningColumnsLoading(false);
    }
  };

  const closeCleaning = () => {
    setSelectedCleaningDataset(null);
    setCleaningColumns([]);
    setCleaningError("");
  };

  const handleCleanSuccess = (result: DatasetCleaningResponse) => {
    setCleaningResult(result);
    void loadDatasets();
  };

  return (
    <div className="min-h-screen space-y-6 bg-[#080d18] p-4 text-slate-100 sm:p-6 lg:p-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
            <Database size={22} />
          </div>

          <div>
            <h1 className="text-2xl font-bold tracking-tight">Datasets</h1>
            <p className="mt-1 text-sm text-slate-400">
              Upload, explore, and manage your datasets.
            </p>
          </div>
        </div>

        <button
          onClick={() => void loadDatasets()}
          disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </div>

      {pageError && (
        <div className="flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
          <AlertCircle size={17} className="mt-0.5 shrink-0" />
          {pageError}
        </div>
      )}

      <section className="space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">
            Upload Dataset
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            Add a CSV or Excel file to your workspace.
          </p>
        </div>

        <DatasetUpload onUploadSuccess={handleUploadSuccess} />
      </section>

      <section className="space-y-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">
            Dataset Library
          </h2>
          <p className="mt-1 text-sm text-slate-400">
            View and inspect your uploaded datasets.
          </p>
        </div>

        <DatasetList
          datasets={datasets}
          total={total}
          loading={loading}
          onRefresh={() => void loadDatasets()}
          onPreview={(dataset) => void previewDataset(dataset)}
          onProfile={(dataset) => void fetchProfile(dataset)}
          onClean={(dataset) => void openCleaning(dataset)}
        />
      </section>

      {(selectedPreview || previewLoading || previewError) && (
        <DatasetPreview
          dataset={selectedPreview}
          loading={previewLoading}
          error={previewError}
          limit={previewLimit}
          onLimitChange={handlePreviewLimitChange}
          onClose={closePreview}
        />
      )}

      {(selectedProfile || profileLoading || profileError) && (
        <DatasetProfile
          profile={selectedProfile}
          loading={profileLoading}
          error={profileError}
          onClose={closeProfile}
        />
      )}

      {selectedCleaningDataset && (
        <>
          {cleaningColumnsLoading ? (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70">
              <div className="flex items-center gap-3 rounded-xl border border-slate-700 bg-[#0d1525] px-6 py-4 text-sm text-slate-300">
                <RefreshCw size={18} className="animate-spin" />
                Loading dataset columns...
              </div>
            </div>
          ) : cleaningError ? (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
              <div className="w-full max-w-md rounded-xl border border-slate-700 bg-[#0d1525] p-5">
                <div className="flex items-start gap-2 text-sm text-red-400">
                  <AlertCircle size={18} className="shrink-0" />
                  {cleaningError}
                </div>

                <button
                  onClick={closeCleaning}
                  className="mt-4 rounded-lg border border-slate-700 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800"
                >
                  Close
                </button>
              </div>
            </div>
          ) : (
            <DatasetCleaning
              dataset={selectedCleaningDataset}
              columns={cleaningColumns}
              onClose={closeCleaning}
              onCleanSuccess={handleCleanSuccess}
            />
          )}
        </>
      )}

      {cleaningResult && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-[#0d1525] p-6">
            <h2 className="text-lg font-semibold text-emerald-400">
              Dataset cleaned successfully
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              A new cleaned dataset has been created. Your original dataset
              remains unchanged.
            </p>

            <div className="mt-5 grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-slate-900 p-3">
                <p className="text-xs text-slate-500">Original rows</p>
                <p className="mt-1 text-lg font-semibold">
                  {cleaningResult.report.original_rows.toLocaleString()}
                </p>
              </div>

              <div className="rounded-lg bg-slate-900 p-3">
                <p className="text-xs text-slate-500">Cleaned rows</p>
                <p className="mt-1 text-lg font-semibold">
                  {cleaningResult.report.cleaned_rows.toLocaleString()}
                </p>
              </div>

              <div className="rounded-lg bg-slate-900 p-3">
                <p className="text-xs text-slate-500">Duplicates removed</p>
                <p className="mt-1 text-lg font-semibold">
                  {cleaningResult.report.duplicates_removed.toLocaleString()}
                </p>
              </div>

              <div className="rounded-lg bg-slate-900 p-3">
                <p className="text-xs text-slate-500">Missing values after</p>
                <p className="mt-1 text-lg font-semibold">
                  {cleaningResult.report.missing_values_after.toLocaleString()}
                </p>
              </div>
            </div>

            <p className="mt-4 text-sm text-slate-300">
              New dataset: {cleaningResult.name}
            </p>

            <button
              onClick={() => {
                setCleaningResult(null);
                closeCleaning();
              }}
              className="mt-5 w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-500"
            >
              Done
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
