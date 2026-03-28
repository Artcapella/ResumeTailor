import React, { useState, useEffect } from 'react'
import {
  Settings, Upload, Link, FileText, Check, Loader2, ExternalLink
} from 'lucide-react'
import {
  getSettings, updateSettings, uploadResume, setLinkedInUrl, checkHealth
} from '../utils/api'

export default function SettingsPage() {
  const [settings, setSettings] = useState({})
  const [health, setHealth] = useState(null)
  const [linkedinUrl, setLinkedinUrl] = useState('')
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState('')
  const [uploading, setUploading] = useState(false)

  useEffect(() => {
    getSettings().then((s) => {
      setSettings(s)
      setLinkedinUrl(s.linkedin_url || '')
    }).catch(() => {})
    checkHealth().then(setHealth).catch(() => {})
  }, [])

  const flash = (m) => { setMsg(m); setTimeout(() => setMsg(''), 3000) }

  const handleSaveLinkedIn = async () => {
    setSaving(true)
    try {
      await setLinkedInUrl(linkedinUrl)
      flash('LinkedIn URL saved')
    } catch (e) {
      flash('Error: ' + e.message)
    }
    setSaving(false)
  }

  const handleResumeUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    try {
      await uploadResume(file)
      flash(`Uploaded: ${file.name}`)
      setSettings((prev) => ({ ...prev, has_default_resume: true }))
    } catch (err) {
      flash('Upload failed: ' + err.message)
    }
    setUploading(false)
  }

  return (
    <div className="p-6 max-w-2xl mx-auto">
      <h2 className="text-xl font-semibold mb-6 flex items-center gap-2">
        <Settings className="w-5 h-5" /> Settings
      </h2>

      {msg && (
        <div className="mb-4 px-4 py-2 bg-green-50 text-green-700 rounded-lg text-sm flex items-center gap-2">
          <Check className="w-4 h-4" /> {msg}
        </div>
      )}

      {/* System status */}
      <section className="mb-8">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">System Status</h3>
        <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-2">
          <div className="flex items-center gap-2 text-sm">
            <div className={`w-2 h-2 rounded-full ${health?.ollama_connected ? 'bg-green-500' : 'bg-red-500'}`} />
            Ollama: {health?.ollama_connected ? 'Connected' : 'Disconnected'}
          </div>
          <div className="flex items-center gap-2 text-sm">
            <div className={`w-2 h-2 rounded-full ${health?.model_loaded ? 'bg-green-500' : 'bg-yellow-500'}`} />
            Model: {health?.model_loaded ? health.model_name : 'Not loaded'}
          </div>
          {!health?.model_loaded && (
            <p className="text-xs text-gray-500 mt-2">
              Run <code className="bg-gray-100 px-1 rounded">ollama pull qwen3:8b</code> to download the model.
              Set <code className="bg-gray-100 px-1 rounded">OLLAMA_MODELS=D:\ollama_models</code> to store on D: drive.
            </p>
          )}
        </div>
      </section>

      {/* Default Resume */}
      <section className="mb-8">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">Default Resume</h3>
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <p className="text-sm text-gray-500 mb-3">
            Upload your current resume as a reference. The AI uses it for style consistency.
          </p>
          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 px-4 py-2 border border-gray-300 rounded-lg text-sm cursor-pointer hover:bg-gray-50">
              {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
              {uploading ? 'Uploading…' : 'Upload Resume'}
              <input type="file" accept=".pdf,.docx,.doc" onChange={handleResumeUpload} className="hidden" />
            </label>
            {settings.has_default_resume && (
              <span className="text-sm text-green-600 flex items-center gap-1">
                <FileText className="w-4 h-4" /> Resume uploaded
              </span>
            )}
          </div>
        </div>
      </section>

      {/* LinkedIn */}
      <section className="mb-8">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">LinkedIn Integration</h3>
        <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-4">
          <div>
            <label className="block text-sm text-gray-600 mb-1">LinkedIn Profile URL</label>
            <div className="flex gap-2">
              <input
                type="url"
                value={linkedinUrl}
                onChange={(e) => setLinkedinUrl(e.target.value)}
                placeholder="https://linkedin.com/in/yourprofile"
                className="flex-1 p-2 border border-gray-300 rounded-lg text-sm"
              />
              <button onClick={handleSaveLinkedIn} disabled={saving}
                className="px-3 py-2 bg-tailor-600 text-white rounded-lg text-sm hover:bg-tailor-700 disabled:opacity-50">
                Save
              </button>
            </div>
          </div>

          <div className="border-t border-gray-100 pt-4">
            <p className="text-sm text-gray-600 mb-2">
              Or import your data export for richer integration:
            </p>
            <ol className="text-xs text-gray-500 space-y-1 mb-3">
              <li>1. Go to LinkedIn → Settings → Data Privacy → Get a copy of your data</li>
              <li>2. Select "Want something in particular?" and check relevant categories</li>
              <li>3. Download the ZIP and upload it on the Experience → Import tab</li>
            </ol>
            <a
              href="https://www.linkedin.com/mypreferences/d/download-my-data"
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-tailor-600 hover:text-tailor-700 flex items-center gap-1"
            >
              Open LinkedIn Data Export <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>
      </section>

      {/* Ollama config tips */}
      <section className="mb-8">
        <h3 className="text-sm font-semibold text-gray-700 mb-3">Model Configuration</h3>
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <div className="text-sm text-gray-600 space-y-2">
            <p>
              ResumeTailor uses <strong>Qwen3-8B</strong> via Ollama for local generation.
              The model supports built-in thinking mode for better reasoning.
            </p>
            <p>To store models on your D: drive, set the environment variable:</p>
            <code className="block bg-gray-100 px-3 py-2 rounded text-xs font-mono">
              OLLAMA_MODELS=D:\ollama_models
            </code>
            <p>Then pull the model:</p>
            <code className="block bg-gray-100 px-3 py-2 rounded text-xs font-mono">
              ollama pull qwen3:8b
            </code>
          </div>
        </div>
      </section>
    </div>
  )
}
