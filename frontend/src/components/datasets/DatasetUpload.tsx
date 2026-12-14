
import { useRef, useState } from "react";
import {
  Upload,
  FileSpreadsheet,
  FileText,
  CheckCircle2,
  AlertCircle,
  LoaderCircle,
} from "lucide-react";

import { uploadDataset } from "../../lib/datasets";
import type { UploadResponse } from "./types";

type DatasetUploadProps = {
  onUploadSuccess: (dataset: UploadResponse) => void;
};

export default function DatasetUpload({
  onUploadSuccess,
}: DatasetUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleUpload = async (file?: File) => {
    if (!file || uploading) return;

    setError("");
    setSuccess("");

    const extension = file.name.split(".").pop()?.toLowerCase();

    if (!["csv", "xlsx"].includes(extension || "")) {
      setError("Only CSV and XLSX files are supported.");
      return;
    }

    const maxSize = 20 * 1024 * 1024;

    if (file.size > maxSize) {
      setError("File size must be less than 20 MB.");
      return;
    }

    try {
      setUploading(true);

      const result = await uploadDataset(file);

      setSuccess(`${file.name} uploaded successfully.`);
      onUploadSuccess(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong during upload."
      );
    } finally {
      setUploading(false);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);

    if (!uploading) {
      void handleUpload(event.dataTransfer.files?.[0]);
    }
  };

  return (
    <div className="space-y-4">
      <div
        onDragOver={(event) => {
          event.preventDefault();
          if (!uploading) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => {
          if (!uploading) fileInputRef.current?.click();
        }}
        className={`relative flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition ${
          dragging
            ? "border-blue-400 bg-blue-500/10"
            : "border-slate-700 bg-slate-900/50 hover:border-blue-500/60 hover:bg-slate-800/50"
        } ${uploading ? "cursor-not-allowed opacity-70" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx"
          disabled={uploading}
          className="hidden"
          onChange={(event) => handleUpload(event.target.files?.[0])}
        />

        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-xl bg-blue-500/10 text-blue-400">
          {uploading ? (
            <LoaderCircle size={28} className="animate-spin" />
          ) : (
            <Upload size={28} />
          )}
        </div>

        <h3 className="text-base font-semibold text-slate-100">
          {uploading ? "Uploading dataset..." : "Upload your dataset"}
        </h3>

        <p className="mt-2 text-sm text-slate-400">
          Drag and drop your file here, or click to browse
        </p>

        <p className="mt-3 text-xs text-slate-500">
          Supported formats: CSV, XLSX · Maximum size: 20 MB
        </p>

        <div className="mt-5 flex items-center gap-4 text-xs text-slate-400">
          <span className="flex items-center gap-1.5">
            <FileText size={15} />
            CSV
          </span>
          <span className="flex items-center gap-1.5">
            <FileSpreadsheet size={15} />
            Excel
          </span>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
          <AlertCircle size={17} className="mt-0.5 shrink-0" />
          {error}
        </div>
      )}

      {success && (
        <div className="flex items-start gap-2 rounded-lg border border-emerald-500/20 bg-emerald-500/10 p-3 text-sm text-emerald-400">
          <CheckCircle2 size={17} className="mt-0.5 shrink-0" />
          {success}
        </div>
      )}
    </div>
  );
}
