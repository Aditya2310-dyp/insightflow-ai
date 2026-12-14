
import { apiRequest } from "./api";

import type {
  DatasetListResponse,
  UploadResponse,
  DatasetPreview,
  DatasetProfile,
  DatasetCleaningRequest,
  DatasetCleaningResponse,
} from "../components/datasets/types";

// Fetch all datasets
export function getDatasets(limit = 100): Promise<DatasetListResponse> {
  return apiRequest<DatasetListResponse>(
    `/datasets?limit=${limit}`
  );
}

// Upload a CSV or Excel dataset
export function uploadDataset(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  return apiRequest<UploadResponse>("/datasets/upload", {
    method: "POST",
    body: formData,
  });
}

// Fetch dataset preview
export function getDatasetPreview(
  datasetId: string,
  limit = 10
): Promise<DatasetPreview> {
  return apiRequest<DatasetPreview>(
    `/datasets/${encodeURIComponent(datasetId)}/preview?limit=${limit}`
  );
}

// Generate dataset profile
export function getDatasetProfile(
  datasetId: string
): Promise<DatasetProfile> {
  return apiRequest<DatasetProfile>(
    `/datasets/${encodeURIComponent(datasetId)}/profile`
  );
}

// Clean a dataset
export function cleanDataset(
  datasetId: string,
  cleaningRequest: DatasetCleaningRequest
): Promise<DatasetCleaningResponse> {
  return apiRequest<DatasetCleaningResponse>(
    `/datasets/${encodeURIComponent(datasetId)}/clean`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(cleaningRequest),
    }
  );
}
