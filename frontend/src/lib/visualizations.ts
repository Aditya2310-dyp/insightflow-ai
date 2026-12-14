
import { apiRequest } from "./api";

export type ChartType =
  | "bar"
  | "line"
  | "scatter"
  | "pie"
  | "histogram"
  | "heatmap";

export type AggregationType =
  | "sum"
  | "mean"
  | "median"
  | "count";

export type VisualizationRequest = {
  chart_type: ChartType;
  x_column?: string | null;
  y_column?: string | null;
  aggregation?: AggregationType;
  bins?: number;
  limit?: number;
};

export type VisualizationResponse = {
  dataset_id: string;
  dataset_name: string;
  chart_type: string;
  title: string;
  x_axis_label?: string | null;
  y_axis_label?: string | null;
  data: Record<string, unknown>[];
  labels: string[];
  matrix: (number | null)[][];
};

export type SavedVisualization = {
  id: string;
  dataset_id: string;
  dataset_name: string;
  title: string;
  chart_type: string;
  x_axis_label?: string | null;
  y_axis_label?: string | null;
  data: Record<string, unknown>[];
  labels: string[];
  matrix: (number | null)[][];
  created_at: string;
};

export function generateVisualization(
  datasetId: string,
  request: VisualizationRequest
): Promise<VisualizationResponse> {
  return apiRequest<VisualizationResponse>(
    `/datasets/${encodeURIComponent(datasetId)}/visualizations`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(request),
    }
  );
}

// Save a generated visualization
export function saveVisualization(
  visualization: VisualizationResponse
): Promise<{ message: string; id: string }> {
  return apiRequest("/visualizations", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(visualization),
  });
}

// Get all saved visualizations
export async function getSavedVisualizations(): Promise<{
  total: number;
  visualizations: SavedVisualization[];
}> {
  return apiRequest("/visualizations");
}

// Delete a saved visualization
export function deleteSavedVisualization(
  visualizationId: string
): Promise<{ message: string; id: string }> {
  return apiRequest(
    `/visualizations/${encodeURIComponent(visualizationId)}`,
    {
      method: "DELETE",
    }
  );
}
