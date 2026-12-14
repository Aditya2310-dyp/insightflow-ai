
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = localStorage.getItem("insightflow_token");

  const headers = new Headers(options.headers);

  // Attach JWT to authenticated requests.
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  // Set JSON content type when sending JSON.
  // Do not set it for FormData uploads.
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // Clear an expired or invalid session.
    localStorage.removeItem("insightflow_token");
    localStorage.removeItem("insightflow_user");

    window.dispatchEvent(new Event("auth:unauthorized"));

    throw new Error("Your session has expired. Please sign in again.");
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;

    try {
      const error = await response.json();
      message = error.detail || message;
    } catch {
      // Keep the default error message.
    }

    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export { API_BASE_URL };
