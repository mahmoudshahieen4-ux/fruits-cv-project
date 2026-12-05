import { useState, useRef } from 'react'
import { Upload, Brain, Loader, CheckCircle, XCircle, Info } from 'lucide-react'

interface PredictionResult {
  success: boolean
  model_trained: boolean
  model_used?: string
  predicted_class?: string
  confidence?: number
  confidence_percentage?: string
  top_5_predictions?: Record<string, number>
  preprocessing_steps?: string[]
  message?: string
  available_models?: string[]
}

interface Model {
  name: string
  display_name: string
  available: boolean
}

const LiveClassifier = () => {
  const [selectedImage, setSelectedImage] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [selectedModel, setSelectedModel] = useState<string>('vgg16')
  const [models, setModels] = useState<Model[]>([])
  const [prediction, setPrediction] = useState<PredictionResult | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isDragging, setIsDragging] = useState(false)
  const [loadingModels, setLoadingModels] = useState(true)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Load available models on mount
  useState(() => {
    fetch('http://localhost:8000/models')
      .then(res => res.json())
      .then(data => {
        setModels(data.models || [])
        // Set first available model as default
        const firstAvailable = data.models?.find((m: Model) => m.available)
        if (firstAvailable) {
          setSelectedModel(firstAvailable.name)
        }
      })
      .catch(err => console.error('Error loading models:', err))
      .finally(() => setLoadingModels(false))
  })

  const handleFileSelect = (file: File) => {
    if (file && file.type.startsWith('image/')) {
      setSelectedFile(file)
      const reader = new FileReader()
      reader.onload = (e) => {
        setSelectedImage(e.target?.result as string)
      }
      reader.readAsDataURL(file)
      setPrediction(null)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFileSelect(file)
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handlePredict = async () => {
    if (!selectedFile) return

    setIsLoading(true)
    setPrediction(null)

    const formData = new FormData()
    formData.append('file', selectedFile)

    try {
      const response = await fetch(
        `http://localhost:8000/predict?model_name=${selectedModel}`,
        {
          method: 'POST',
          body: formData,
        }
      )

      const data = await response.json()
      setPrediction(data)
    } catch (error) {
      console.error('Prediction error:', error)
      setPrediction({
        success: false,
        model_trained: false,
        message: 'Error connecting to API. Make sure the backend is running.',
      })
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <h2 className="text-2xl font-bold text-white mb-2">Live Fruit Classifier</h2>
        <p className="text-gray-400">
          Upload an image of a fruit to classify it using Transfer Learning models
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Left Panel - Upload & Model Selection */}
        <div className="space-y-6">
          {/* Upload Area */}
          <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
            <h3 className="text-lg font-semibold text-white mb-4">Upload Image</h3>
            
            <div
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onClick={() => fileInputRef.current?.click()}
              className={`
                border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
                transition-all duration-200
                ${isDragging
                  ? 'border-blue-500 bg-blue-500/10'
                  : 'border-gray-600 hover:border-gray-500'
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
                    Supports JPG, PNG
                  </p>
                </div>
              )}
            </div>
            
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={(e) => {
                const file = e.target.files?.[0]
                if (file) handleFileSelect(file)
              }}
              className="hidden"
            />
          </div>

          {/* Model Selection */}
          <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
            <h3 className="text-lg font-semibold text-white mb-4">Select Model</h3>
            
            {loadingModels ? (
              <div className="flex items-center justify-center py-8">
                <Loader className="w-6 h-6 animate-spin text-blue-500" />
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
                      ${selectedModel === model.name
                        ? 'bg-blue-600 text-white shadow-lg'
                        : model.available
                        ? 'bg-gray-700 text-gray-200 hover:bg-gray-600'
                        : 'bg-gray-700/50 text-gray-500 cursor-not-allowed'
                      }
                    `}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <Brain className="w-5 h-5" />
                        <span className="font-medium">{model.display_name}</span>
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
              disabled={!selectedFile || isLoading}
              className={`
                w-full mt-6 py-3 rounded-lg font-semibold
                transition-all duration-200
                ${selectedFile && !isLoading
                  ? 'bg-blue-600 hover:bg-blue-700 text-white'
                  : 'bg-gray-700 text-gray-500 cursor-not-allowed'
                }
              `}
            >
              {isLoading ? (
                <span className="flex items-center justify-center gap-2">
                  <Loader className="w-5 h-5 animate-spin" />
                  Predicting...
                </span>
              ) : (
                'Predict'
              )}
            </button>
          </div>
        </div>

        {/* Right Panel - Results */}
        <div className="space-y-6">
          {/* Preprocessing Steps */}
          {prediction?.preprocessing_steps && (
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                <Info className="w-5 h-5 text-blue-500" />
                Preprocessing Steps
              </h3>
              <ul className="space-y-2">
                {prediction.preprocessing_steps.map((step, idx) => (
                  <li key={idx} className="text-sm text-gray-300 flex items-start gap-2">
                    <span className="text-blue-500 font-mono">{idx + 1}.</span>
                    {step}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Prediction Result */}
          {prediction && (
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <h3 className="text-lg font-semibold text-white mb-4">Prediction Result</h3>
              
              {prediction.success && prediction.model_trained ? (
                <div className="space-y-4">
                  {/* Main Prediction */}
                  <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4">
                    <p className="text-sm text-gray-400 mb-1">Predicted Class</p>
                    <p className="text-2xl font-bold text-green-400 capitalize">
                      {prediction.predicted_class}
                    </p>
                    <p className="text-lg text-gray-300 mt-2">
                      Confidence: {prediction.confidence_percentage}
                    </p>
                    
                    {/* Confidence Bar */}
                    <div className="mt-3 bg-gray-700 rounded-full h-3 overflow-hidden">
                      <div
                        className="bg-green-500 h-full transition-all duration-500"
                        style={{ width: `${(prediction.confidence || 0) * 100}%` }}
                      />
                    </div>
                  </div>

                  {/* Top 5 Predictions */}
                  {prediction.top_5_predictions && (
                    <div>
                      <p className="text-sm font-medium text-gray-400 mb-3">
                        Top 5 Predictions
                      </p>
                      <div className="space-y-2">
                        {Object.entries(prediction.top_5_predictions).map(([fruit, prob]) => (
                          <div key={fruit} className="flex items-center gap-3">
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
                <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-4">
                  <p className="text-yellow-400">{prediction.message}</p>
                  {prediction.available_models && prediction.available_models.length > 0 && (
                    <p className="text-sm text-gray-400 mt-2">
                      Available models: {prediction.available_models.join(', ')}
                    </p>
                  )}
                </div>
              )}

              <div className="mt-4 text-xs text-gray-500">
                Model used: {prediction.model_used || selectedModel}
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
                  Supported fruits: Abiu, Acai, Acerola, Ackee, Ambarella, Apple, Apricot, Avocado, Banana
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default LiveClassifier
