
import { useState } from "react";
import {
  X,
  Sparkles,
  LoaderCircle,
  AlertCircle,
  CheckCircle2,
  Trash2,
  Plus,
  ArrowRight,
} from "lucide-react";

import { cleanDataset } from "../../lib/datasets";
import type {
  Dataset,
  DatasetCleaningRequest,
  DatasetCleaningResponse,
  MissingValueRule,
  TypeConversionRule,
  TextCleaningRule,
} from "./types";

type DatasetCleaningProps = {
  dataset: Dataset;
  columns: string[];
  onClose: () => void;
  onCleanSuccess: (result: DatasetCleaningResponse) => void;
};

export default function DatasetCleaning({
  dataset,
  columns,
  onClose,
  onCleanSuccess,
}: DatasetCleaningProps) {
  const [removeDuplicates, setRemoveDuplicates] = useState(false);
  const [missingValues, setMissingValues] = useState<MissingValueRule[]>([]);
  const [typeConversions, setTypeConversions] = useState<TypeConversionRule[]>([]);
  const [textCleaning, setTextCleaning] = useState<TextCleaningRule[]>([]);
  const [dropColumns, setDropColumns] = useState<string[]>([]);
  const [renameColumns, setRenameColumns] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const addMissingRule = () => {
    setMissingValues((previous) => [
      ...previous,
      { column: "", strategy: "drop" },
    ]);
  };

  const updateMissingRule = (
    index: number,
    updates: Partial<MissingValueRule>
  ) => {
    setMissingValues((previous) =>
      previous.map((rule, i) =>
        i === index ? { ...rule, ...updates } : rule
      )
    );
  };

  const addTypeConversion = () => {
    setTypeConversions((previous) => [
      ...previous,
      { column: "", target_type: "string" },
    ]);
  };

  const updateTypeConversion = (
    index: number,
    updates: Partial<TypeConversionRule>
  ) => {
    setTypeConversions((previous) =>
      previous.map((rule, i) =>
        i === index ? { ...rule, ...updates } : rule
      )
    );
  };

  const addTextCleaning = () => {
    setTextCleaning((previous) => [
      ...previous,
      {
        column: "",
        strip_whitespace: true,
        case: "none",
      },
    ]);
  };

  const updateTextCleaning = (
    index: number,
    updates: Partial<TextCleaningRule>
  ) => {
    setTextCleaning((previous) =>
      previous.map((rule, i) =>
        i === index ? { ...rule, ...updates } : rule
      )
    );
  };

  const handleDropColumn = (column: string, checked: boolean) => {
    setDropColumns((previous) =>
      checked
        ? [...previous, column]
        : previous.filter((item) => item !== column)
    );
  };

  const handleRename = (column: string, value: string) => {
    setRenameColumns((previous) => ({
      ...previous,
      [column]: value,
    }));
  };

  const handleClean = async () => {
  setError("");
  setSuccess("");

  const validMissingRules = missingValues.filter((rule) => rule.column);
  const validTypeRules = typeConversions.filter((rule) => rule.column);
  const validTextRules = textCleaning.filter((rule) => rule.column);

  const duplicateColumns = [
    ...validMissingRules.map((rule) => rule.column),
    ...validTypeRules.map((rule) => rule.column),
    ...validTextRules.map((rule) => rule.column),
    ...Object.entries(renameColumns)
      .filter(([, value]) => value.trim())
      .map(([column]) => column),
  ];

  const conflictingColumns = duplicateColumns.filter((column) =>
    dropColumns.includes(column)
  );

  if (conflictingColumns.length > 0) {
    setError(
      `Remove dropped columns from other cleaning operations: ${[
        ...new Set(conflictingColumns),
      ].join(", ")}.`
    );
    return;
  }

  const constantRuleWithoutValue = validMissingRules.find(
    (rule) =>
      rule.strategy === "constant" &&
      (rule.value === undefined || rule.value === null || rule.value === "")
  );

  if (constantRuleWithoutValue) {
    setError(
      `Enter a replacement value for column "${constantRuleWithoutValue.column}".`
    );
    return;
  }

  const requestBody: DatasetCleaningRequest = {
    remove_duplicates: removeDuplicates,
    missing_values: validMissingRules,
    drop_columns: dropColumns,
    rename_columns: Object.fromEntries(
      Object.entries(renameColumns)
        .filter(([, value]) => value.trim())
        .map(([column, value]) => [column, value.trim()])
    ),
    type_conversions: validTypeRules,
    text_cleaning: validTextRules,
  };

  try {
    setLoading(true);

    const result = await cleanDataset(dataset.id, requestBody);

    setSuccess("Dataset cleaned successfully.");
    onCleanSuccess(result);
  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Something went wrong while cleaning the dataset."
    );
  } finally {
    setLoading(false);
  }
};

const availableColumns = columns.filter(
  (column) => !dropColumns.includes(column)
);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-[#0d1525] shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div>
            <h2 className="flex items-center gap-2 font-semibold text-slate-100">
              <Sparkles size={19} className="text-purple-400" />
              Clean Dataset
            </h2>
            <p className="mt-1 max-w-[250px] truncate text-xs text-slate-400">
              {dataset.name}
            </p>
          </div>

          <button
            onClick={onClose}
            disabled={loading}
            className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-800 hover:text-white disabled:opacity-50"
            aria-label="Close cleaning"
          >
            <X size={20} />
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto p-5">
          {/* Duplicate Removal */}
          <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
            <label className="flex cursor-pointer items-center gap-3">
              <input
                type="checkbox"
                checked={removeDuplicates}
                onChange={(event) =>
                  setRemoveDuplicates(event.target.checked)
                }
                className="h-4 w-4 accent-blue-500"
              />

              <div>
                <p className="text-sm font-medium text-slate-200">
                  Remove Duplicate Rows
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Remove repeated rows from the dataset.
                </p>
              </div>
            </label>
          </section>

          {/* Missing Values */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-200">
                  Missing Values
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Choose how missing values should be handled.
                </p>
              </div>

              <button
                onClick={addMissingRule}
                className="flex items-center gap-1.5 rounded-lg border border-blue-500/30 px-3 py-2 text-xs text-blue-400 hover:bg-blue-500/10"
              >
                <Plus size={14} />
                Add Rule
              </button>
            </div>

            {missingValues.map((rule, index) => (
              <div
                key={index}
                className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-900/50 p-4 sm:grid-cols-[1fr_1fr_1fr_auto]"
              >
                <select
                  value={rule.column}
                  onChange={(event) =>
                    updateMissingRule(index, {
                      column: event.target.value,
                    })
                  }
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="">Select column</option>
                  {availableColumns.map((column) => (
                    <option key={column} value={column}>
                      {column}
                    </option>
                  ))}
                </select>

                <select
                  value={rule.strategy}
                  onChange={(event) =>
                    updateMissingRule(index, {
                      strategy: event.target.value as MissingValueRule["strategy"],
                      value: undefined,
                    })
                  }
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="drop">Drop missing rows</option>
                  <option value="mean">Fill with mean</option>
                  <option value="median">Fill with median</option>
                  <option value="mode">Fill with mode</option>
                  <option value="constant">Fill with constant</option>
                </select>

                {rule.strategy === "constant" ? (
                  <input
                    value={String(rule.value ?? "")}
                    onChange={(event) =>
                      updateMissingRule(index, {
                        value: event.target.value,
                      })
                    }
                    placeholder="Replacement value"
                    className="min-w-0 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 outline-none focus:border-blue-500"
                  />
                ) : (
                  <div className="flex items-center text-xs text-slate-500">
                    {rule.strategy === "drop"
                      ? "Removes rows"
                      : "Automatically calculated"}
                  </div>
                )}

                <button
                  onClick={() =>
                    setMissingValues((previous) =>
                      previous.filter((_, i) => i !== index)
                    )
                  }
                  className="flex items-center justify-center rounded-lg p-2 text-red-400 hover:bg-red-500/10"
                  title="Remove rule"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </section>

          {/* Type Conversion */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-200">
                  Data Type Conversion
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Convert columns to another data type.
                </p>
              </div>

              <button
                onClick={addTypeConversion}
                className="flex items-center gap-1.5 rounded-lg border border-blue-500/30 px-3 py-2 text-xs text-blue-400 hover:bg-blue-500/10"
              >
                <Plus size={14} />
                Add Rule
              </button>
            </div>

            {typeConversions.map((rule, index) => (
              <div
                key={index}
                className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-900/50 p-4 sm:grid-cols-[1fr_auto_1fr_auto]"
              >
                <select
                  value={rule.column}
                  onChange={(event) =>
                    updateTypeConversion(index, {
                      column: event.target.value,
                    })
                  }
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="">Select column</option>
                  {availableColumns.map((column) => (
                    <option key={column} value={column}>
                      {column}
                    </option>
                  ))}
                </select>

                <div className="hidden items-center text-slate-500 sm:flex">
                  <ArrowRight size={17} />
                </div>

                <select
                  value={rule.target_type}
                  onChange={(event) =>
                    updateTypeConversion(index, {
                      target_type: event.target.value as TypeConversionRule["target_type"],
                    })
                  }
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="string">String</option>
                  <option value="integer">Integer</option>
                  <option value="float">Float</option>
                  <option value="datetime">Datetime</option>
                  <option value="boolean">Boolean</option>
                </select>

                <button
                  onClick={() =>
                    setTypeConversions((previous) =>
                      previous.filter((_, i) => i !== index)
                    )
                  }
                  className="flex items-center justify-center rounded-lg p-2 text-red-400 hover:bg-red-500/10"
                  title="Remove rule"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </section>

          {/* Text Cleaning */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-slate-200">
                  Text Cleaning
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Remove whitespace and standardize text casing.
                </p>
              </div>

              <button
                onClick={addTextCleaning}
                className="flex items-center gap-1.5 rounded-lg border border-blue-500/30 px-3 py-2 text-xs text-blue-400 hover:bg-blue-500/10"
              >
                <Plus size={14} />
                Add Rule
              </button>
            </div>

            {textCleaning.map((rule, index) => (
              <div
                key={index}
                className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-slate-900/50 p-4 sm:grid-cols-[1fr_1fr_auto]"
              >
                <select
                  value={rule.column}
                  onChange={(event) =>
                    updateTextCleaning(index, {
                      column: event.target.value,
                    })
                  }
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="">Select column</option>
                  {availableColumns.map((column) => (
                    <option key={column} value={column}>
                      {column}
                    </option>
                  ))}
                </select>

                <select
                  value={rule.case}
                  onChange={(event) =>
                    updateTextCleaning(index, {
                      case: event.target.value as TextCleaningRule["case"],
                    })
                  }
                  className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200"
                >
                  <option value="none">Keep original case</option>
                  <option value="lower">Lowercase</option>
                  <option value="upper">UPPERCASE</option>
                  <option value="title">Title Case</option>
                </select>

                <button
                  onClick={() =>
                    setTextCleaning((previous) =>
                      previous.filter((_, i) => i !== index)
                    )
                  }
                  className="flex items-center justify-center rounded-lg p-2 text-red-400 hover:bg-red-500/10"
                  title="Remove rule"
                >
                  <Trash2 size={16} />
                </button>

                <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-400 sm:col-span-2">
                  <input
                    type="checkbox"
                    checked={rule.strip_whitespace}
                    onChange={(event) =>
                      updateTextCleaning(index, {
                        strip_whitespace: event.target.checked,
                      })
                    }
                    className="h-4 w-4 accent-blue-500"
                  />
                  Remove leading and trailing whitespace
                </label>
              </div>
            ))}
          </section>

          {/* Rename Columns */}
          <section className="space-y-3">
            <div>
              <h3 className="font-semibold text-slate-200">
                Rename Columns
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Enter a new name only for columns you want to rename.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {availableColumns.map((column) => (
                <div key={column}>
                  <label className="mb-1.5 block text-xs text-slate-400">
                    {column}
                  </label>
                  <input
                    value={renameColumns[column] || ""}
                    onChange={(event) =>
                      handleRename(column, event.target.value)
                    }
                    placeholder="New column name"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 outline-none focus:border-blue-500"
                  />
                </div>
              ))}
            </div>
          </section>

          {/* Drop Columns */}
          <section className="space-y-3">
            <div>
              <h3 className="font-semibold text-slate-200">
                Drop Columns
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Selected columns will be removed from the cleaned dataset.
              </p>
            </div>

            <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-800 bg-slate-900/50 p-4 sm:grid-cols-2">
              {columns.map((column) => (
                <label
                  key={column}
                  className="flex cursor-pointer items-center gap-2 text-sm text-slate-300"
                >
                  <input
                    type="checkbox"
                    checked={dropColumns.includes(column)}
                    onChange={(event) =>
                      handleDropColumn(column, event.target.checked)
                    }
                    className="h-4 w-4 accent-red-500"
                  />
                  {column}
                </label>
              ))}
            </div>
          </section>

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

        <div className="flex flex-wrap justify-end gap-3 border-t border-slate-800 px-5 py-4">
          <button
            onClick={onClose}
            disabled={loading}
            className="rounded-lg border border-slate-700 px-4 py-2.5 text-sm text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
          >
            Cancel
          </button>

          <button
            onClick={handleClean}
            disabled={loading}
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <LoaderCircle size={16} className="animate-spin" />
                Cleaning...
              </>
            ) : (
              <>
                <Sparkles size={16} />
                Clean Dataset
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
