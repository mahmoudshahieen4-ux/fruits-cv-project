import { useState, useEffect } from 'react'
import { Database, BarChart3, Image as ImageIcon, Loader, AlertCircle } from 'lucide-react'
import { getEda, API_URL, type EdaData } from '../api'

const EDASection = () => {
  const [edaData, setEdaData] = useState<EdaData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getEda()
      .then(data => {
        setEdaData(data)
        setLoading(false)
        setError(null)
      })
      .catch(err => {
        setError(err.message)
        setLoading(false)
      })
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader className="w-12 h-12 animate-spin text-blue-500" />
      </div>
    )
  }

  if (error || !edaData) {
    return (
      <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-8 text-center">
        <AlertCircle className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h3 className="text-xl font-semibold text-red-400 mb-2">EDA Data Not Available</h3>
        <p className="text-gray-300 mb-4">
          Generate the EDA outputs from <code className="bg-gray-800 px-2 py-1 rounded">notebooks/01_dataset_and_eda.ipynb</code>
        </p>
        <p className="text-sm text-gray-400">{error}</p>
        <button
          onClick={() => window.location.reload()}
          className="mt-4 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg"
        >
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      {/* Header */}
      <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <h2 className="text-2xl font-bold text-white mb-2 flex items-center gap-3">
          <Database className="w-8 h-8 text-blue-500" />
          Exploratory Data Analysis & Preprocessing
        </h2>
        <p className="text-gray-400">
          Dataset statistics, visualization, and preprocessing pipeline details
        </p>
      </div>

      {/* Overview Stats */}
      <div className="grid md:grid-cols-3 lg:grid-cols-5 gap-4">
        <div className="bg-gradient-to-br from-blue-600 to-blue-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{edaData.num_classes}</div>
          <div className="text-blue-100 text-sm mt-1">Fruit Classes</div>
        </div>
        
        <div className="bg-gradient-to-br from-green-600 to-green-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{edaData.total_images?.toLocaleString()}</div>
          <div className="text-green-100 text-sm mt-1">Total Images</div>
        </div>
        
        <div className="bg-gradient-to-br from-purple-600 to-purple-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{edaData.train?.total_images?.toLocaleString()}</div>
          <div className="text-purple-100 text-sm mt-1">Training Images</div>
        </div>
        
        <div className="bg-gradient-to-br from-orange-600 to-orange-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{edaData.validation?.total_images?.toLocaleString()}</div>
          <div className="text-orange-100 text-sm mt-1">Validation Images</div>
        </div>

        <div className="bg-gradient-to-br from-pink-600 to-pink-700 rounded-xl p-6 text-white">
          <div className="text-3xl font-bold">{edaData.test?.total_images?.toLocaleString()}</div>
          <div className="text-pink-100 text-sm mt-1">Test Images</div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Class Distribution */}
        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-green-500" />
            Class Distribution
          </h3>
          
          {edaData.train?.class_counts && (
            <div className="space-y-3">
              {Object.entries(edaData.train.class_counts).map(([fruit, count]) => (
                <div key={fruit} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-300 capitalize">{fruit}</span>
                    <span className="text-gray-400">{count as number} images</span>
                  </div>
                  <div className="bg-gray-700 rounded-full h-2 overflow-hidden">
                    <div
                      className="bg-green-500 h-full transition-all"
                      style={{
                        width: `${((count as number) / (edaData.train?.total_images || 1)) * 100}%`
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Image Dimensions */}
        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
            <ImageIcon className="w-5 h-5 text-blue-500" />
            Image Dimensions
          </h3>
          
          {edaData.common_dimensions && (
            <div className="space-y-3">
              <p className="text-sm text-gray-400 mb-4">Most common image sizes:</p>
              {edaData.common_dimensions.map((dim: { size: string; count: number }, idx: number) => (
                <div key={idx} className="flex items-center justify-between p-3 bg-gray-700/50 rounded-lg">
                  <span className="text-gray-300 font-mono">{dim.size}</span>
                  <span className="text-blue-400">{dim.count} images</span>
                </div>
              ))}
              
              <div className="mt-4 pt-4 border-t border-gray-700">
                <p className="text-xs text-gray-400">Color Modes:</p>
                {edaData.common_modes?.map((mode: { mode: string; count: number }, idx: number) => (
                  <div key={idx} className="flex justify-between text-sm mt-2">
                    <span className="text-gray-300">{mode.mode}</span>
                    <span className="text-gray-400">{mode.count} images</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Visualizations */}
      {edaData.visualizations && (
        <div className="grid lg:grid-cols-2 gap-6">
          {edaData.visualizations.class_distribution && (
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <h3 className="text-lg font-semibold text-white mb-4">Class Distribution Plot</h3>
              <img
                src={`${API_URL}${edaData.visualizations.class_distribution}`}
                alt="Class Distribution"
                className="w-full rounded-lg"
              />
            </div>
          )}
          
          {edaData.visualizations.sample_grid && (
            <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
              <h3 className="text-lg font-semibold text-white mb-4">Sample Images Grid</h3>
              <img
                src={`${API_URL}${edaData.visualizations.sample_grid}`}
                alt="Sample Grid"
                className="w-full rounded-lg"
              />
            </div>
          )}
        </div>
      )}

      {/* Preprocessing Pipeline */}
      {edaData.preprocessing && (
        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-4">Preprocessing Pipeline</h3>
          
          <div className="grid md:grid-cols-2 gap-6">
            <div>
              <h4 className="text-sm font-medium text-blue-400 mb-3">Image Processing</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between p-2 bg-gray-700/50 rounded">
                  <span className="text-gray-400">Target Size:</span>
                  <span className="text-white font-mono">
                    {edaData.preprocessing.target_size[0]}×{edaData.preprocessing.target_size[1]}
                  </span>
                </div>
                <div className="flex justify-between p-2 bg-gray-700/50 rounded">
                  <span className="text-gray-400">Color Mode:</span>
                  <span className="text-white">{edaData.preprocessing.color_mode}</span>
                </div>
                <div className="flex justify-between p-2 bg-gray-700/50 rounded">
                  <span className="text-gray-400">Train/Val Split:</span>
                  <span className="text-white">{edaData.preprocessing.train_val_split}</span>
                </div>
                <div className="flex justify-between p-2 bg-gray-700/50 rounded">
                  <span className="text-gray-400">InceptionV3 Input:</span>
                  <span className="text-white font-mono">299×299</span>
                </div>
              </div>
            </div>
            
            <div>
              <h4 className="text-sm font-medium text-green-400 mb-3">Data Augmentation</h4>
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-sm">
                  <div className={`w-2 h-2 rounded-full ${edaData.preprocessing.augmentation.enabled ? 'bg-green-500' : 'bg-red-500'}`} />
                  <span className="text-gray-300">
                    {edaData.preprocessing.augmentation.enabled ? 'Enabled' : 'Disabled'}
                  </span>
                </div>
                {edaData.preprocessing.augmentation.enabled && (
                  <ul className="mt-3 space-y-1">
                    {edaData.preprocessing.augmentation.techniques.map((technique: string, idx: number) => (
                      <li key={idx} className="text-sm text-gray-300 flex items-start gap-2">
                        <span className="text-green-500">✓</span>
                        {technique}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>
          
          <div className="mt-4 p-4 bg-blue-500/10 border border-blue-500/20 rounded-lg">
            <p className="text-sm text-blue-200">
              <strong>Normalization:</strong> {edaData.preprocessing.normalization}
            </p>
          </div>
        </div>
      )}

      {/* Target Classes */}
      {edaData.target_classes && (
        <div className="bg-gray-800 rounded-xl p-6 border border-gray-700">
          <h3 className="text-lg font-semibold text-white mb-4">Target Fruit Classes</h3>
          <div className="grid grid-cols-3 md:grid-cols-5 gap-3">
            {edaData.target_classes.map((fruit: string, idx: number) => (
              <div
                key={idx}
                className="bg-gradient-to-br from-purple-600/20 to-blue-600/20 border border-purple-500/30 rounded-lg p-3 text-center"
              >
                <span className="text-sm text-white capitalize">{fruit}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default EDASection
