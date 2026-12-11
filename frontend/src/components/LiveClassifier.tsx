import { useState, useRef, useEffect } from "react";
import {
  Upload,
  Brain,
  Loader,
  CheckCircle,
  XCircle,
  AlertCircle,
} from "lucide-react";
import { getModels, predict, type Model, type PredictionResult } from "../api";

// Validation constants
const MAX_FILE_SIZE = 5 * 1024 * 1024; // 5MB
const MAX_DIMENSIONS = 5000; // 5000x5000px
const ALLOWED_TYPES = new Set([
  "image/jpeg",
  "image/png",
  "image/webp",
  "image/gif",
  "image/bmp",
]);

interface ValidationError {
  type: "error" | "warning";
  message: string;
}

const LiveClassifier = () => {
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedModel, setSelectedModel] = useState<string>("");
  const [models, setModels] = useState<Model[]>([]);
  const [prediction, setPrediction] = useState<PredictionResult | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [loadingModels, setLoadingModels] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modelsError, setModelsError] = useState<string | null>(null);
  const [validationWarning, setValidationWarning] =
    useState<ValidationError | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Validate image file
  const validateImage = (file: File): ValidationError | null => {
    // Check type
    if (!ALLOWED_TYPES.has(file.type)) {
      return {
        type: "error",
        message: `Invalid file type. Allowed: JPG, PNG, WebP, GIF, BMP`,
      };
    }

    // Check size
    if (file.size > MAX_FILE_SIZE) {
      return {
        type: "error",
        message: `File too large. Maximum size: ${MAX_FILE_SIZE / (1024 * 1024)}MB`,
      };
    }

    if (file.size === 0) {
      return {
        type: "error",
        message: "File is empty",
      };
    }

    // Warning for large files (but still allowed)
    if (file.size > 2 * 1024 * 1024) {
      return {
        type: "warning",
        message: `Large file (${(file.size / (1024 * 1024)).toFixed(1)}MB). Upload may take longer.`,
      };
    }

    return null;
  };

  // Get user-friendly error message
  const getFriendlyErrorMessage = (error: unknown): string => {
    if (error instanceof Error) {
      const msg = error.message;

      if (
        msg.includes("Model not trained") ||
        msg.includes("not trained yet")
      ) {
        return "This model is not trained yet. Please select another model.";
      }
      if (msg.includes("Failed to fetch") || msg.includes("NetworkError")) {
        return "Cannot connect to server. Please make sure the backend is running on port 8000.";
      }
      if (msg.includes("413") || msg.includes("too large")) {
        return "Image file is too large. Please use an image smaller than 5MB.";
      }
      if (
        msg.includes("Invalid or corrupted") ||
        msg.includes("invalid image")
      ) {
        return "The image file is corrupted or invalid. Please try another image.";
      }
      if (msg.includes("429") || msg.includes("rate limit")) {
        return "Too many requests. Please wait a moment and try again.";
      }
      if (msg.includes("dimensions too large")) {
        return "Image dimensions are too large. Maximum: 5000x5000 pixels.";
      }
      if (msg.includes("Invalid file type")) {
        return "Invalid file type. Please upload a JPG, PNG, WebP, GIF, or BMP image.";
      }

      return msg;
    }
    return "An unexpected error occurred. Please try again.";
  };

  // Load available models on mount
  useEffect(() => {
    getModels()
      .then((data) => {
        setModels(data || []);
        // Prefer VGG16 for its strongest recorded test result; fall back to
        // the first available checkpoint if VGG16 has not been trained.
        const preferred = data?.find(
          (m: Model) => m.name === "vgg16" && m.available,
        );
        const firstAvailable = data?.find((m: Model) => m.available);
        const defaultModel = preferred || firstAvailable;
        if (defaultModel) {
          setSelectedModel(defaultModel.name);
        }
        setModelsError(null);
      })
      .catch((err) => {
        console.error("Error loading models:", err);
        setModelsError("Failed to connect to API. Make sure the backend is running.");
      })
      .finally(() => setLoadingModels(false));
  }, []);

  const handleFileSelect = (file: File) => {
    // Reset states
    setValidationWarning(null);
    setError(null);

    // Validate file
    const validation = validateImage(file);

    if (validation) {
      if (validation.type === "error") {
        setError(validation.message);
        return;
      } else if (validation.type === "warning") {
        setValidationWarning(validation);
      }
    }

    // Load image to check dimensions
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new Image();
      img.onload = () => {
        // Check dimensions
        if (img.width > MAX_DIMENSIONS || img.height > MAX_DIMENSIONS) {
          setError(
            `Image dimensions too large. Maximum: ${MAX_DIMENSIONS}x${MAX_DIMENSIONS}px. Current: ${img.width}x${img.height}px`,
          );
          return;
        }

        // All validations passed
        setSelectedImage(e.target?.result as string);
        setSelectedFile(file);
        setPrediction(null);
      };
      img.onerror = () => {
        setError("Failed to load image. The file may be corrupted.");
      };
      img.src = e.target?.result as string;
    };
    reader.onerror = () => {
      setError("Failed to read file.");
    };
    reader.readAsDataURL(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFileSelect(file);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handlePredict = async () => {
    if (!selectedFile) return;

    setIsLoading(true);
    setPrediction(null);
    setError(null);
    setValidationWarning(null);

    try {
      const data = await predict(selectedFile, selectedModel);
      setPrediction(data);
    } catch (err) {
      console.error("Prediction error:", err);
      const friendlyMessage = getFriendlyErrorMessage(err);
      setError(friendlyMessage);
      setPrediction({
        success: false,
        model: selectedModel,
        predicted_class: "",
        confidence: 0,
        all_probabilities: {},
        error: friendlyMessage,
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <h2 className="text-2xl font-bold text-white mb-2">
          Live Fruit Classifier
        </h2>
        <p className="text-gray-400">
          Upload an image and compare a CNN trained from scratch with
          ImageNet-pretrained CNN architectures.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Left Panel - Upload & Model Selection */}
        <div className="space-y-6">
          {/* Upload Area */}
          <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
            <h3 className="text-lg font-semibold text-white mb-4">
              Upload Image
            </h3>

            <div
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onClick={() => fileInputRef.current?.click()}
              className={`
                border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
                transition-all duration-200
                ${
                  isDragging
                    ? "border-blue-500 bg-blue-500/10"
                    : "border-gray-600 hover:border-gray-500"
                }
              `}
            >
              {selectedImage ? (
                <div className="space-y-4">
                  <img
                    src={selectedImage}
                    alt="Selected"
                    className="max-h-64 mx-auto rounded-lg shadow-lg"
                  />
                  <p className="text-sm text-gray-400">
                    Click or drag to change image
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  <Upload className="w-16 h-16 mx-auto text-gray-500" />
                  <p className="text-gray-300">
                    Drag & drop an image here or click to browse
                  </p>
                  <p className="text-sm text-gray-500">
                    Supports JPG, PNG, WebP, GIF, and BMP
                  </p>
                </div>
              )}
            </div>

            <input
              ref={fileInputRef}
              type="file"
              accept=".jpg,.jpeg,.png,.webp,.gif,.bmp"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFileSelect(file);
              }}
              className="hidden"
            />

            {/* Validation Warning */}
            {validationWarning && (
              <div className="mt-4 bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-3 flex items-start gap-2">
                <AlertCircle className="w-5 h-5 text-yellow-400 flex-shrink-0 mt-0.5" />
                <p className="text-sm text-yellow-300">
                  {validationWarning.message}
                </p>
              </div>
            )}
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-3">
              <p className="text-red-400 text-sm">{error}</p>
            </div>
          )}

          {/* Model Selection */}
          <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
            <h3 className="text-lg font-semibold text-white mb-4">
              Select Model
            </h3>

            {loadingModels ? (
              <div className="flex items-center justify-center py-8">
                <Loader className="w-6 h-6 animate-spin text-blue-500" />
              </div>
            ) : modelsError ? (
              <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4">
                <p className="text-red-400 text-sm">{modelsError}</p>
                <button
                  onClick={() => window.location.reload()}
                  className="mt-3 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm"
                >
                  Retry
                </button>
              </div>
            ) : models.length === 0 ? (
              <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-4">
                <p className="text-yellow-400 text-sm">
                  No models available. Train models first.
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                {models.map((model) => (
                  <button
                    key={model.name}
                    onClick={() => setSelectedModel(model.name)}
                    disabled={!model.available}
                    className={`
                      w-full p-4 rounded-lg text-left transition-all
                      ${
                        selectedModel === model.name
                          ? "bg-blue-600 text-white shadow-lg"
                          : model.available
                            ? "bg-gray-700 text-gray-200 hover:bg-gray-600"
                            : "bg-gray-700/50 text-gray-500 cursor-not-allowed"
                      }
                    `}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <Brain className="w-5 h-5" />
                        <span className="font-medium">
                          {model.display_name}
                        </span>
                      </div>
                      {model.available ? (
                        <CheckCircle className="w-5 h-5 text-green-400" />
                      ) : (
                        <XCircle className="w-5 h-5 text-red-400" />
                      )}
                    </div>
                    {!model.available && (
                      <p className="text-xs mt-2">Model not trained yet</p>
                    )}
                  </button>
                ))}
              </div>
            )}

            <button
              onClick={handlePredict}
              disabled={
                !selectedFile ||
                isLoading ||
                !selectedModel ||
                !models.find((m) => m.name === selectedModel)?.available
              }
              className={`
                w-full mt-6 py-3 rounded-lg font-semibold
                transition-all duration-200
                ${
                  selectedFile &&
                  !isLoading &&
                  selectedModel &&
                  models.find((m) => m.name === selectedModel)?.available
                    ? "bg-blue-600 hover:bg-blue-700 text-white"
                    : "bg-gray-700 text-gray-500 cursor-not-allowed"
                }
              `}
            >
              {isLoading ? (
                <span className="flex items-center justify-center gap-2">
                  <Loader className="w-5 h-5 animate-spin" />
                  Predicting...
                </span>
              ) : (
                "Predict"
              )}
            </button>
          </div>
        </div>

        {/* Right Panel - Results */}
        <div className="space-y-6">
          {/* Prediction Result */}
          {prediction && (
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <h3 className="text-lg font-semibold text-white mb-4">
                Prediction Result
              </h3>

              {prediction.success ? (
                <div className="space-y-4">
                  {/* Main Prediction */}
                  <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4">
                    <p className="text-sm text-gray-400 mb-1">
                      Predicted Class
                    </p>
                    <p className="text-2xl font-bold text-green-400 capitalize">
                      {prediction.predicted_class}
                    </p>
                    <p className="text-lg text-gray-300 mt-2">
                      Confidence: {(prediction.confidence * 100).toFixed(2)}%
                    </p>

                    {/* Confidence Bar */}
                    <div className="mt-3 bg-gray-700 rounded-full h-3 overflow-hidden">
                      <div
                        className="bg-green-500 h-full transition-all duration-500"
                        style={{
                          width: `${(prediction.confidence || 0) * 100}%`,
                        }}
                      />
                    </div>
                  </div>

                  {/* Top 5 Predictions */}
                  {prediction.all_probabilities && (
                    <div>
                      <p className="text-sm font-medium text-gray-400 mb-3">
                        Top 5 Predictions
                      </p>
                      <div className="space-y-2">
                        {Object.entries(prediction.all_probabilities)
                          .sort(([, a], [, b]) => b - a)
                          .slice(0, 5)
                          .map(([fruit, prob]) => (
                            <div
                              key={fruit}
                              className="flex items-center gap-3"
                            >
                              <span className="text-sm text-gray-300 w-24 capitalize">
                                {fruit}
                              </span>
                              <div className="flex-1 bg-gray-700 rounded-full h-2 overflow-hidden">
                                <div
                                  className="bg-blue-500 h-full transition-all duration-300"
                                  style={{ width: `${prob * 100}%` }}
                                />
                              </div>
                              <span className="text-sm text-gray-400 w-16 text-right">
                                {(prob * 100).toFixed(1)}%
                              </span>
                            </div>
                          ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="bg-red-500/10 border border-red-500/30 rounded-lg p-4">
                  <p className="text-red-400">
                    {prediction.error || "Prediction failed"}
                  </p>
                </div>
              )}

              <div className="mt-4 text-xs text-gray-500">
                Model used: {prediction.model || selectedModel}
              </div>
            </div>
          )}

          {/* Info Panel */}
          {!prediction && !selectedImage && (
            <div className="bg-blue-500/10 border border-blue-500/30 rounded-xl p-6">
              <h4 className="font-semibold text-blue-400 mb-2">How to use:</h4>
              <ol className="space-y-2 text-sm text-gray-300">
                <li>1. Upload an image of a fruit</li>
                <li>2. Select a trained model</li>
                <li>3. Click "Predict" to classify</li>
                <li>4. View the results and preprocessing steps</li>
              </ol>

              <div className="mt-4 pt-4 border-t border-blue-500/20">
                <p className="text-xs text-gray-400">
                  Supported fruits: Abiu, Acai, Acerola, Ackee, Ambarella,
                  Apple, Apricot, Avocado, Banana
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default LiveClassifier;
