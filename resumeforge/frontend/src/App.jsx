import React, { useState, useEffect } from 'react'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { Scissors, Database, Layout, Settings, Info } from 'lucide-react'
import GeneratePage from './pages/GeneratePage'
import DatabasePage from './pages/DatabasePage'
import TemplatesPage from './pages/TemplatesPage'
import SettingsPage from './pages/SettingsPage'
import InfoPage from './pages/InfoPage'
import { checkHealth } from './utils/api'

const NAV_ITEMS = [
  { to: '/', icon: Scissors, label: 'Generate' },
  { to: '/database', icon: Database, label: 'Experience' },
  { to: '/templates', icon: Layout, label: 'Templates' },
  { to: '/settings', icon: Settings, label: 'Settings' },
  { to: '/info', icon: Info, label: 'How It Works' },
]

export default function App() {
  const [health, setHealth] = useState(null)

  useEffect(() => {
    checkHealth().then(setHealth).catch(() => setHealth({ status: 'error' }))
    const interval = setInterval(() => {
      checkHealth().then(setHealth).catch(() => setHealth({ status: 'error' }))
    }, 30000)
    return () => clearInterval(interval)
  }, [])

  return (
    <BrowserRouter>
      <div className="min-h-screen flex">
        {/* Sidebar */}
        <nav className="w-56 bg-white border-r border-gray-200 flex flex-col">
          <div className="p-4 border-b border-gray-200">
            <h1 className="text-lg font-bold text-tailor-700 flex items-center gap-2">
              <Scissors className="w-5 h-5" />
              ResumeTailor
            </h1>
            <p className="text-xs text-gray-400 mt-1">AI-powered applications</p>
          </div>

          <div className="flex-1 p-2 space-y-1">
            {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-tailor-50 text-tailor-700'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`
                }
              >
                <Icon className="w-4 h-4" />
                {label}
              </NavLink>
            ))}
          </div>

          {/* Status indicator */}
          <div className="p-3 border-t border-gray-200">
            <div className="flex items-center gap-2 text-xs">
              <div
                className={`w-2 h-2 rounded-full ${
                  health?.ollama_connected ? 'bg-green-500' : 'bg-red-500'
                }`}
              />
              <span className="text-gray-500">
                {health?.ollama_connected
                  ? `Ollama: ${health.model_name}`
                  : 'Ollama disconnected'}
              </span>
            </div>
          </div>
        </nav>

        {/* Main content */}
        <main className="flex-1 overflow-auto">
          <Routes>
            <Route path="/" element={<GeneratePage />} />
            <Route path="/database" element={<DatabasePage />} />
            <Route path="/templates" element={<TemplatesPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/info" element={<InfoPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}
