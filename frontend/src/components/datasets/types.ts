

export type Dataset = {
  id: string;
  name: string;
  description?: string | null;
};

export type DatasetListResponse = {
  total: number;
  datasets: Dataset[];
};

export type UploadResponse = {
  id: string;
  name: string;
  file_type: string;
  file_size: number;
  status: string;
  uploaded_at: string;
};

// Dataset preview

export type DatasetPreview = {
  id: string;
  name: string;
  columns: string[];
  total_rows: number;
  preview_rows: number;
  data: Record<string, unknown>[];
};

// Dataset profile

export type NumericStatistics = {
  mean: number | null;
  median: number | null;
  std: number | null;
  min: number | null;
  max: number | null;
  q1: number | null;
  q3: number | null;
};

export type TopValue = {
  value: unknown;
  count: number;
};

export type ColumnProfile = {
  name: string;
  data_type: string;
  missing_count: number;
  missing_percentage: number;
  unique_count: number;
  numeric_statistics: NumericStatistics | null;
  top_values: TopValue[];
};

export type DatasetProfile = {
  id: string;
  name: string;
  total_rows: number;
  total_columns: number;
  total_cells: number;
  memory_usage_bytes: number;
  missing_cells: number;
  missing_percentage: number;
  duplicate_rows: number;
  quality_score: number;
  column_profiles: ColumnProfile[];
};

// Dataset cleaning request

export type MissingValueRule = {
  column: string;
  strategy: "drop" | "mean" | "median" | "mode" | "constant";
  value?: unknown;
};

export type TypeConversionRule = {
  column: string;
  target_type: "string" | "integer" | "float" | "datetime" | "boolean";
};

export type TextCleaningRule = {
  column: string;
  strip_whitespace: boolean;
  case: "none" | "lower" | "upper" | "title";
};

export type DatasetCleaningRequest = {
  remove_duplicates: boolean;
  missing_values: MissingValueRule[];
  drop_columns: string[];
  rename_columns: Record<string, string>;
  type_conversions: TypeConversionRule[];
  text_cleaning: TextCleaningRule[];
};

// Dataset cleaning response

export type CleaningReport = {
  original_rows: number;
  cleaned_rows: number;
  original_columns: number;
  cleaned_columns: number;
  duplicates_removed: number;
  missing_values_before: number;
  missing_values_after: number;
  dropped_columns: string[];
  renamed_columns: Record<string, string>;
  converted_columns: string[];
  cleaned_text_columns: string[];
};

export type DatasetCleaningResponse = {
  id: string;
  original_dataset_id: string;
  name: string;
  file_type: string;
  status: string;
  report: CleaningReport;
};
