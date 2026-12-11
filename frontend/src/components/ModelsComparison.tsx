import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle,
  Clock,
  Layers,
  Loader,
  TrendingUp,
  XCircle,
} from "lucide-react";
import { API_URL, type Model } from "../api";

interface ComparisonData {
  model_name: string;
  test_accuracy?: number;
  macro_f1?: number;
  test_samples?: number;
  inference_time_per_image?: number;
}

interface ModelsData {
  models: Model[];
  total_models: number;
  available_count: number;
  comparison: ComparisonData[];
  num_classes: number;
}

const ModelsComparison = () => {
  const [modelsData, setModelsData] = useState<ModelsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_URL}/models`)
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Failed to load models: ${response.status}`);
        }
        return response.json() as Promise<ModelsData>;
      })
      .then(setModelsData)
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : "Failed to load model data");
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[400px] items-center justify-center">
        <Loader className="h-12 w-12 animate-spin text-blue-500" />
      </div>
    );
  }

  if (!modelsData) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-8 text-center">
        <AlertCircle className="mx-auto mb-4 h-16 w-16 text-red-400" />
        <h3 className="text-xl font-semibold text-red-400">
          Could not load model information
        </h3>
        <p className="mt-2 text-sm text-gray-400">{error}</p>
        <button
          onClick={() => window.location.reload()}
          className="mt-4 rounded-lg bg-red-600 px-4 py-2 text-white hover:bg-red-700"
        >
          Retry
        </button>
      </div>
    );
  }

  const evaluatedModels = [...modelsData.comparison].sort(
    (left, right) => (right.macro_f1 ?? 0) - (left.macro_f1 ?? 0),
  );
  const bestAccuracy = modelsData.comparison.reduce<number | null>(
    (best, model) =>
      model.test_accuracy !== undefined
        ? Math.max(best ?? 0, model.test_accuracy)
        : best,
    null,
  );

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="rounded-xl border border-gray-700 bg-gray-800 p-6">
        <h2 className="mb-2 flex items-center gap-3 text-2xl font-bold text-white">
          <TrendingUp className="h-8 w-8 text-green-500" />
          Model comparison
        </h2>
        <p className="text-gray-400">
          The active set keeps one from-scratch baseline and four transfer-learning
          architectures. Scores below come from the held-out test split.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        <Stat label="Active models" value={modelsData.total_models} />
        <Stat label="Available checkpoints" value={modelsData.available_count} />
        <Stat label="Fruit classes" value={modelsData.num_classes} />
        <Stat
          label="Best test accuracy"
          value={bestAccuracy === null ? "Not evaluated" : `${(bestAccuracy * 100).toFixed(2)}%`}
        />
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {modelsData.models.map((model) => {
          const metrics = modelsData.comparison.find(
            (row) => row.model_name === model.name,
          );
          const architecture = model.architecture;

          return (
            <article
              key={model.name}
              className="rounded-xl border border-gray-700 bg-gray-800 p-6 transition-colors hover:border-blue-500/50"
            >
              <div className="mb-3 flex items-center justify-between gap-3">
                <h3 className="text-lg font-semibold text-white">
                  {model.display_name}
                </h3>
                {model.available ? (
                  <CheckCircle
                    className="h-5 w-5 shrink-0 text-green-500"
                    aria-label="Checkpoint available"
                  />
                ) : (
                  <XCircle
                    className="h-5 w-5 shrink-0 text-gray-500"
                    aria-label="Checkpoint not available"
                  />
                )}
              </div>
              {architecture && (
                <>
                  <p className="mb-3 text-sm text-blue-300">
                    {architecture.family}
                  </p>
                  <p className="mb-4 min-h-10 text-sm text-gray-400">
                    {architecture.description}
                  </p>
                  <div className="mb-4 flex items-center justify-between border-b border-gray-700 pb-3 text-sm">
                    <span className="flex items-center gap-2 text-gray-400">
                      <Layers className="h-4 w-4" />
                      Depth / parameters
                    </span>
                    <span className="text-gray-200">
                      {architecture.layers} / {architecture.params}
                    </span>
                  </div>
                </>
              )}
              {metrics ? (
                <div className="space-y-2 text-sm">
                  <Metric label="Test accuracy" value={formatPercent(metrics.test_accuracy)} />
                  <Metric label="Macro-F1" value={formatPercent(metrics.macro_f1)} />
                  <Metric
                    label="Inference / image"
                    value={
                      metrics.inference_time_per_image === undefined
                        ? "N/A"
                        : `${(metrics.inference_time_per_image * 1000).toFixed(1)} ms`
                    }
                    icon={<Clock className="h-3 w-3" />}
                  />
                  {metrics.test_samples !== undefined && (
                    <p className="pt-1 text-xs text-gray-500">
                      Evaluated on {metrics.test_samples} test images
                    </p>
                  )}
                </div>
              ) : (
                <p className="border-t border-gray-700 pt-3 text-sm text-gray-500">
                  {model.available
                    ? "Run full evaluation to see test metrics."
                    : "Train this model to create an available checkpoint."}
                </p>
              )}
            </article>
          );
        })}
      </div>

      {evaluatedModels.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-gray-700 bg-gray-800 p-6">
          <h3 className="mb-4 text-lg font-semibold text-white">
            Held-out test results (sorted by macro-F1)
          </h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700 text-gray-400">
                <th className="px-4 py-3 text-left font-medium">Model</th>
                <th className="px-4 py-3 text-right font-medium">Test accuracy</th>
                <th className="px-4 py-3 text-right font-medium">Macro-F1</th>
                <th className="px-4 py-3 text-right font-medium">Inference / image</th>
              </tr>
            </thead>
            <tbody>
              {evaluatedModels.map((model, index) => (
                <tr
                  key={model.model_name}
                  className={`border-b border-gray-700/50 ${
                    index === 0 ? "bg-green-500/10" : ""
                  }`}
                >
                  <td className="px-4 py-3 font-medium text-white">
                    {index === 0 ? "🏆 " : ""}
                    {model.model_name.replaceAll("_", " ")}
                  </td>
                  <td className="px-4 py-3 text-right text-gray-200">
                    {formatPercent(model.test_accuracy)}
                  </td>
                  <td className="px-4 py-3 text-right font-semibold text-green-300">
                    {formatPercent(model.macro_f1)}
                  </td>
                  <td className="px-4 py-3 text-right text-gray-300">
                    {model.inference_time_per_image === undefined
                      ? "N/A"
                      : `${(model.inference_time_per_image * 1000).toFixed(1)} ms`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="rounded-xl border border-blue-500/30 bg-blue-500/10 p-6">
          <h3 className="mb-2 text-lg font-semibold text-blue-300">
            No full evaluation is available yet
          </h3>
          <p className="mb-3 text-gray-300">
            Train the selected models, then evaluate their checkpoints against
            the held-out test split.
          </p>
          <code className="font-mono text-sm text-green-300">
            python backend/evaluate.py --models all
          </code>
        </div>
      )}
    </div>
  );
};

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl bg-gradient-to-br from-blue-600 to-blue-700 p-6 text-white">
      <div className="text-2xl font-bold">{value}</div>
      <div className="mt-1 text-sm text-blue-100">{label}</div>
    </div>
  );
}

function Metric({
  label,
  value,
  icon,
}: {
  label: string;
  value: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="flex items-center gap-1 text-gray-400">
        {icon}
        {label}
      </span>
      <span className="font-semibold text-gray-100">{value}</span>
    </div>
  );
}

function formatPercent(value?: number) {
  return value === undefined ? "N/A" : `${(value * 100).toFixed(2)}%`;
}

export default ModelsComparison;
