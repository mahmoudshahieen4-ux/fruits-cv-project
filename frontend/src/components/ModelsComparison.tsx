import { useState, useEffect } from "react";
import {
  TrendingUp,
  Loader,
  AlertCircle,
  CheckCircle,
  XCircle,
  Clock,
  Layers,
} from "lucide-react";
import { API_URL, type Model } from "../api";

interface ComparisonData {
  model_name: string;
  best_epoch?: number;
  train_accuracy?: number;
  val_accuracy?: number;
  val_loss?: number;
  training_time_minutes?: number;
  test_accuracy?: number;
  test_loss?: number;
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
  const [modelsError, setModelsError] = useState<string | null>(null);
  
  useEffect(() => {
    // Fetch full models data with comparison
    fetch(`${API_URL}/models`)
      .then(res => res.json())
      .then((data) => {
        setModelsData(data);
        setLoading(false);
        setError(null);
      })
      .catch((err) => {
        console.error("Error loading models:", err);
        setError(err.message);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader className="w-12 h-12 animate-spin text-blue-500" />
      </div>
    );
  }

  if (!modelsData) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-8 text-center">
        <AlertCircle className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h3 className="text-xl font-semibold text-red-400">
          Failed to load models data
        </h3>
        <p className="text-sm text-gray-400 mt-2">{error}</p>
        <button
          onClick={() => window.location.reload()}
          className="mt-4 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg"
        >
          Retry
        </button>
      </div>
    );
  }

  const hasComparison =
    modelsData.comparison && modelsData.comparison.length > 0;

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <h2 className="text-2xl font-bold text-white mb-2 flex items-center gap-3">
          <TrendingUp className="w-8 h-8 text-green-500" />
          Models Comparison
        </h2>
        <p className="text-gray-400">
          Transfer Learning architectures performance comparison
        </p>
      </div>

      {/* Overview Stats */}
      <div className="grid md:grid-cols-4 gap-4">
        <div className="bg-gradient-to-br from-blue-600 to-blue-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{modelsData.total_models}</div>
          <div className="text-blue-100 text-sm mt-1">Total Models</div>
        </div>

        <div className="bg-gradient-to-br from-green-600 to-green-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{modelsData.available_count}</div>
          <div className="text-green-100 text-sm mt-1">Trained Models</div>
        </div>

        <div className="bg-gradient-to-br from-purple-600 to-purple-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{modelsData.num_classes}</div>
          <div className="text-purple-100 text-sm mt-1">Classes</div>
        </div>

        <div className="bg-gradient-to-br from-orange-600 to-orange-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">
            {hasComparison
              ? (
                  Math.max(
                    ...modelsData.comparison.map((m) => m.val_accuracy || 0),
                  ) * 100
                ).toFixed(2) + "%"
              : "N/A"}
          </div>
          <div className="text-orange-100 text-sm mt-1">Best Val Accuracy</div>
          <div className="text-orange-100 text-sm mt-1">Best Accuracy</div>
        </div>
      </div>

      {/* Model Cards */}
      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
        {modelsData.models.map((model) => {
          const comparisonData = modelsData.comparison?.find(
            (c) => c.model_name === model.name,
          );

          return (
            <div
              key={model.name}
              className="bg-gray-800 rounded-xl p-6 border border-gray-700 hover:border-blue-500/50 transition-all"
            >
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-white">
                  {model.display_name}
                </h3>
                {model.available ? (
                  <CheckCircle className="w-6 h-6 text-green-500" />
                ) : (
                  <XCircle className="w-6 h-6 text-red-500" />
                )}
              </div>

              {model.architecture && (
                <div className="space-y-2 mb-4">
                  <div className="flex items-center gap-2 text-sm">
                    <Layers className="w-4 h-4 text-gray-400" />
                    <span className="text-gray-400">Layers:</span>
                    <span className="text-white font-semibold">
                      {model.architecture.layers}
                    </span>
                  </div>

                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">Parameters:</span>
                    <span className="text-blue-400">
                      {model.architecture.params}
                    </span>
                  </div>

                  <div className="flex justify-between text-sm">
                    <span className="text-gray-400">Year:</span>
                    <span className="text-gray-300">
                      {model.architecture.year}
                    </span>
                  </div>
                </div>
              )}

              {comparisonData ? (
                <div className="pt-4 border-t border-gray-700 space-y-2">
                  {comparisonData.val_accuracy !== undefined && (
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-400">Validation Acc:</span>
                      <span className="text-green-400 font-semibold">
                        {(comparisonData.val_accuracy * 100).toFixed(2)}%
                      </span>
                    </div>
                  )}

                  {comparisonData.test_accuracy !== undefined && (
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-400">Test Acc:</span>
                      <span className="text-blue-400 font-semibold">
                        {(comparisonData.test_accuracy * 100).toFixed(2)}%
                      </span>
                    </div>
                  )}

                  {comparisonData.training_time_minutes !== undefined && (
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-400 flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        Training:
                      </span>
                      <span className="text-gray-300">
                        {comparisonData.training_time_minutes.toFixed(1)} min
                      </span>
                    </div>
                  )}
                </div>
              ) : (
                <div className="pt-4 border-t border-gray-700">
                  <p className="text-xs text-gray-500">
                    {model.available ? "No comparison data" : "Not trained yet"}
                  </p>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Comparison Table */}
      {hasComparison && (
        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700 overflow-x-auto">
          <h3 className="text-lg font-semibold text-white mb-4">
            Performance Comparison Table
          </h3>

          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-3 px-4 text-gray-400 font-medium">
                  Model
                </th>
                <th className="text-right py-3 px-4 text-gray-400 font-medium">
                  Train Acc
                </th>
                <th className="text-right py-3 px-4 text-gray-400 font-medium">
                  Val Acc
                </th>
                <th className="text-right py-3 px-4 text-gray-400 font-medium">
                  Val Loss
                </th>
                <th className="text-right py-3 px-4 text-gray-400 font-medium">
                  Best Epoch
                </th>
                <th className="text-right py-3 px-4 text-gray-400 font-medium">
                  Time (min)
                </th>
              </tr>
            </thead>
            <tbody>
              {[...modelsData.comparison]
                .sort((a, b) => (b.val_accuracy || 0) - (a.val_accuracy || 0))
                .map((model, idx) => (
                  <tr
                    key={model.model_name}
                    className={`border-b border-gray-700/50 hover:bg-gray-700/30 transition-colors ${
                      idx === 0 ? "bg-green-500/10" : ""
                    }`}
                  >
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        {idx === 0 && (
                          <span className="text-yellow-500">🏆</span>
                        )}
                        <span className="text-white font-medium capitalize">
                          {model.model_name.replace("_", " ")}
                        </span>
                      </div>
                    </td>
                    <td className="text-right py-3 px-4 text-gray-300">
                      {model.train_accuracy
                        ? (model.train_accuracy * 100).toFixed(2) + "%"
                        : "N/A"}
                    </td>
                    <td className="text-right py-3 px-4 text-green-400 font-semibold">
                      {model.val_accuracy
                        ? (model.val_accuracy * 100).toFixed(2) + "%"
                        : "N/A"}
                    </td>
                    <td className="text-right py-3 px-4 text-gray-300">
                      {model.val_loss ? model.val_loss.toFixed(4) : "N/A"}
                    </td>
                    <td className="text-right py-3 px-4 text-gray-300">
                      {model.best_epoch || "N/A"}
                    </td>
                    <td className="text-right py-3 px-4 text-gray-300">
                      {model.training_time_minutes
                        ? model.training_time_minutes.toFixed(1)
                        : "N/A"}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Training Instructions */}
      {!hasComparison && (
        <div className="bg-blue-500/10 border border-blue-500/30 rounded-xl p-6">
          <h3 className="text-lg font-semibold text-blue-400 mb-3">
            Train Models to See Comparison
          </h3>
          <p className="text-gray-300 mb-4">
            To see performance comparison, you need to train the models first.
          </p>
          <div className="bg-gray-800 rounded-lg p-4 font-mono text-sm">
            <code className="text-green-400">
              python backend/scripts/train_models.py
            </code>
          </div>
          <p className="text-sm text-gray-400 mt-3">
            Training all 4 models will take approximately 60-90 minutes on CPU
            (faster with GPU).
          </p>
        </div>
      )}

      {/* Architecture Details */}
      <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <h3 className="text-lg font-semibold text-white mb-4">
          Architecture Details
        </h3>

        <div className="grid md:grid-cols-2 gap-4">
          {modelsData.models.map((model) => (
            <div key={model.name} className="bg-gray-700/50 rounded-lg p-4">
              <h4 className="font-semibold text-white mb-2">
                {model.display_name}
              </h4>
              {model.architecture && (
                <ul className="space-y-1 text-sm text-gray-300">
                  <li>• {model.architecture.layers} layers deep</li>
                  <li>• ~{model.architecture.params} parameters</li>
                  <li>• Published in {model.architecture.year}</li>
                  <li>• Pre-trained on ImageNet</li>
                  <li>• Fine-tuned for fruit classification</li>
                </ul>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default ModelsComparison;
