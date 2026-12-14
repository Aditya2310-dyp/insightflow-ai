
import { apiRequest, API_BASE_URL } from "./api";

export interface ReportRequest {
  dataset_id: string;
  title: string;
  include_overview: boolean;
  include_data_quality: boolean;
  include_visualizations: boolean;
  include_ai_analysis: boolean;
  include_ai_summary: boolean;
  question:string;
}

export interface ReportSummary {
  id: string;
  title: string;
  dataset_id: string;
  dataset_name: string;
  created_at: string;
}

export interface ReportDetail extends ReportSummary {
  sections: Record<string, unknown>;
}

export interface ReportsResponse {
  total: number;
  reports: ReportSummary[];
}

export async function generateReport(
  request: ReportRequest
): Promise<ReportSummary> {
  return apiRequest("/reports", {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export async function getReports(): Promise<ReportsResponse> {
  return apiRequest("/reports");
}

export async function getReport(
  reportId: string
): Promise<ReportDetail> {
  return apiRequest(`/reports/${reportId}`);
}

export async function deleteReport(
  reportId: string
): Promise<void> {
  return apiRequest(`/reports/${reportId}`, {
    method: "DELETE",
  });
}

export async function downloadReport(
  reportId: string,
  format: "pdf" | "xlsx"
): Promise<void> {
  const token = localStorage.getItem("insightflow_token");

  const response = await fetch(
    `${API_BASE_URL}/reports/${reportId}/export/${format}`,
    {
      headers: token
        ? { Authorization: `Bearer ${token}` }
        : {},
    }
  );

  if (response.status === 401) {
    localStorage.removeItem("insightflow_token");
    localStorage.removeItem("insightflow_user");
    window.dispatchEvent(new Event("auth:unauthorized"));
    throw new Error("Your session has expired. Please sign in again.");
  }

  if (!response.ok) {
    throw new Error("Failed to download report.");
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = `report_${reportId}.${format}`;
  document.body.appendChild(link);
  link.click();
  link.remove();

  URL.revokeObjectURL(url);
}
