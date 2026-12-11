const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export { API_URL };

// Request timeout in milliseconds
const REQUEST_TIMEOUT = 30000; // 30 seconds
const MAX_RETRIES = 2; // Retry failed requests twice

export interface Model {
  name: string;
  display_name: string;
  available: boolean;
  architecture?: {
    layers: number;
    params: string;
    family: string;
    description: string;
  };
}

export interface EdaData {
  total_images: number;
  num_classes: number;
  classes: string[];
  images_per_class: Record<string, number>;
  image_size: [number, number];
  color_mode: string;
  target_classes?: string[];
  train?: {
    class_counts: Record<string, number>;
    total_images: number;
  };
  validation?: {
    class_counts: Record<string, number>;
    total_images: number;
  };
  test?: {
    class_counts: Record<string, number>;
    total_images: number;
  };
  common_dimensions?: Array<{ size: string; count: number }>;
  common_modes?: Array<{ mode: string; count: number }>;
  visualizations?: {
    class_distribution: string | null;
    sample_grid: string | null;
  };
  preprocessing?: {
    target_size: [number, number];
    target_size_by_model?: Record<string, number[]>;
    color_mode: string;
    normalization: string;
    augmentation: {
      enabled: boolean;
      techniques: string[];
    };
    train_val_split: string;
  };
}

export interface PredictionResult {
  success: boolean;
  model: string;
  predicted_class: string;
  confidence: number;
  all_probabilities: Record<string, number>;
  error?: string;
}

/**
 * Fetch with timeout support
 */
async function fetchWithTimeout(
  url: string,
  options?: RequestInit,
  timeout = REQUEST_TIMEOUT
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const res = await fetch(url, { ...options, signal: controller.signal });
    clearTimeout(timeoutId);
    return res;
  } catch (err) {
    clearTimeout(timeoutId);
    if (err instanceof Error && err.name === "AbortError") {
      throw new Error("Request timeout. Please try again.");
    }
    throw err;
  }
}

/**
 * Fetch with retry logic for server errors
 */
async function fetchWithRetry(
  url: string,
  options?: RequestInit,
  retries = MAX_RETRIES
): Promise<Response> {
  for (let i = 0; i <= retries; i++) {
    try {
      const res = await fetchWithTimeout(url, options);

      // If successful or client error (4xx), return immediately
      if (res.ok || (res.status >= 400 && res.status < 500)) {
        return res;
      }

      // Server error (5xx), retry if we have attempts left
      if (i < retries) {
        const delay = 1000 * (i + 1); // Exponential backoff: 1s, 2s
        await new Promise((r) => setTimeout(r, delay));
        continue;
      }

      return res;
    } catch (err) {
      if (i === retries) throw err;

      // Network error, retry
      const delay = 1000 * (i + 1);
      await new Promise((r) => setTimeout(r, delay));
    }
  }

  throw new Error("Max retries reached");
}

export async function getModels(): Promise<Model[]> {
  const res = await fetchWithRetry(`${API_URL}/models`);
  if (!res.ok) {
    throw new Error(`Failed to fetch models: ${res.status} ${res.statusText}`);
  }
  const data = await res.json();
  return data.models;
}

export async function getEda(): Promise<EdaData> {
  const res = await fetchWithRetry(`${API_URL}/eda`);
  if (!res.ok) {
    throw new Error(`Failed to fetch EDA data: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

export async function predict(
  file: File,
  modelName: string
): Promise<PredictionResult> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("model_name", modelName);

  const res = await fetchWithRetry(`${API_URL}/predict`, {
    method: "POST",
    body: formData,
  });

  if (res.status === 409) {
    // Model not trained
    const errorData = await res.json();
    throw new Error(errorData.detail?.message || "Model not trained yet");
  }

  if (res.status === 429) {
    // Rate limit exceeded
    throw new Error("Too many requests. Please wait a moment and try again.");
  }

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || `Prediction failed: ${res.status}`);
  }

  return res.json();
}
