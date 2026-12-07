const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export { API_URL };

export interface Model {
  name: string;
  display_name: string;
  available: boolean;
  architecture?: {
    layers: number;
    params: string;
    year: number;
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
  common_dimensions?: Array<{ size: string; count: number }>;
  common_modes?: Array<{ mode: string; count: number }>;
  visualizations?: {
    class_distribution: string | null;
    sample_grid: string | null;
  };
  preprocessing?: {
    target_size: [number, number];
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

export async function getModels(): Promise<Model[]> {
  const res = await fetch(`${API_URL}/models`);
  if (!res.ok) {
    throw new Error(`Failed to fetch models: ${res.status} ${res.statusText}`);
  }
  const data = await res.json();
  return data.models;
}

export async function getEda(): Promise<EdaData> {
  const res = await fetch(`${API_URL}/eda`);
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

  const res = await fetch(`${API_URL}/predict`, {
    method: "POST",
    body: formData,
  });

  if (res.status === 409) {
    // Model not trained
    const errorData = await res.json();
    throw new Error(errorData.detail?.message || "Model not trained yet");
  }

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || `Prediction failed: ${res.status}`);
  }

  return res.json();
}
