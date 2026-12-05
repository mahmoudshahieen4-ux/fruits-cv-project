import { useState } from 'react'
import { Brain, Database, TrendingUp } from 'lucide-react'
import LiveClassifier from './components/LiveClassifier'
import EDASection from './components/EDASection'
import ModelsComparison from './components/ModelsComparison'

type TabType = 'classifier' | 'eda' | 'comparison'

function App() {
  const [activeTab, setActiveTab] = useState<TabType>('classifier')

  const tabs = [
    { id: 'classifier' as TabType, label: 'Live Classifier', icon: Brain },
    { id: 'eda' as TabType, label: 'EDA & Preprocessing', icon: Database },
    { id: 'comparison' as TabType, label: 'Models Comparison', icon: TrendingUp },
  ]

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900">
      {/* Header */}
      <header className="bg-gray-800/50 backdrop-blur-lg border-b border-gray-700">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center gap-3 mb-6">
            <Brain className="w-8 h-8 text-blue-500" />
            <h1 className="text-3xl font-bold text-white">
              Fruits CV Classification
            </h1>
          </div>
          
          {/* Tabs */}
          <nav className="flex gap-2 overflow-x-auto">
            {tabs.map((tab) => {
              const Icon = tab.icon
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`
                    flex items-center gap-2 px-6 py-3 rounded-lg font-medium
                    transition-all duration-200 whitespace-nowrap
                    ${activeTab === tab.id
                      ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/50'
                      : 'bg-gray-700/50 text-gray-300 hover:bg-gray-700'
                    }
                  `}
                >
                  <Icon className="w-5 h-5" />
                  {tab.label}
                </button>
              )
            })}
          </nav>
        </div>
      </header>

      {/* Content */}
      <main className="container mx-auto px-4 py-8">
        {activeTab === 'classifier' && <LiveClassifier />}
        {activeTab === 'eda' && <EDASection />}
        {activeTab === 'comparison' && <ModelsComparison />}
      </main>

      {/* Footer */}
      <footer className="bg-gray-800/30 border-t border-gray-700 mt-16">
        <div className="container mx-auto px-4 py-6 text-center text-gray-400">
          <p>Fruits CV Project - Transfer Learning with TensorFlow & FastAPI</p>
        </div>
      </footer>
    </div>
  )
}

export default App
