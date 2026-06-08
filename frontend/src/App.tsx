import { useState, useEffect } from 'react'
import { Routes, Route, Navigate, Link } from 'react-router-dom'
import ChatPage from './pages/ChatPage'
import ConversationsPage from './pages/ConversationsPage'
import SettingsPage from './pages/SettingsPage'
import DashboardPage from './pages/DashboardPage'
import { getSettings } from './services/api'

function App() {
  const [hasProvider, setHasProvider] = useState<boolean | null>(null)

  useEffect(() => {
    getSettings()
      .then(data => {
        setHasProvider(data.active_provider !== null)
      })
      .catch(() => setHasProvider(false))
  }, [])

  if (hasProvider === null) {
    return <div className="flex items-center justify-center h-screen">Loading...</div>
  }

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <nav className="w-64 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-4 border-b border-gray-200">
          <h1 className="text-xl font-bold text-gray-800">Ollive</h1>
          <p className="text-sm text-gray-500">LLM Inference Logger</p>
        </div>
        
        <div className="flex-1 p-4 space-y-2">
          <Link 
            to="/" 
            className="block px-4 py-2 rounded-lg hover:bg-gray-100 text-gray-700"
          >
            New Chat
          </Link>
          <Link 
            to="/conversations" 
            className="block px-4 py-2 rounded-lg hover:bg-gray-100 text-gray-700"
          >
            Conversations
          </Link>
          <Link 
            to="/dashboard" 
            className="block px-4 py-2 rounded-lg hover:bg-gray-100 text-gray-700"
          >
            Dashboard
          </Link>
          <Link 
            to="/settings" 
            className="block px-4 py-2 rounded-lg hover:bg-gray-100 text-gray-700"
          >
            Settings
          </Link>
        </div>
      </nav>

      {/* Main content */}
      <main className="flex-1 overflow-hidden">
        <Routes>
          <Route path="/" element={
            hasProvider ? <ChatPage /> : <Navigate to="/settings" />
          } />
          <Route path="/conversations" element={<ConversationsPage />} />
          <Route path="/conversations/:id" element={<ChatPage />} />
          <Route path="/settings" element={<SettingsPage onProviderConfigured={() => setHasProvider(true)} />} />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
