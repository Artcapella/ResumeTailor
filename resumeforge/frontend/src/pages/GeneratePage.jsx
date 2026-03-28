import React, { useState, useEffect, useCallback } from 'react'
import {
  Play, Plus, FileText, FileCheck, Brain, BarChart3,
  Shield, Download, Loader2, ChevronDown, ChevronUp,
  MessageSquare, AlertTriangle, CheckCircle, X
} from 'lucide-react'
import {
  startGeneration, getQueueStatus, getJobResult,
  subscribeToJob, getTemplates
} from '../utils/api'

const STATUS_LABELS = {
  queued: 'Waiting in queue…',
  analyzing: 'Analyzing job description…',
  researching: 'Researching company…',
  matching: 'Matching experience…',
  generating: 'Generating content…',
  humanizing: 'Humanizing language…',
  rendering: 'Rendering PDF…',
  sanitizing: 'Cleaning metadata…',
  scanning: 'ATS compatibility scan…',
  complete: 'Complete',
  failed: 'Failed',
}

export default function GeneratePage() {
  const [jobText, setJobText] = useState('')
  const [notes, setNotes] = useState('')
  const [genResume, setGenResume] = useState(true)
  const [genCoverLetter, setGenCoverLetter] = useState(true)
  const [optOut, setOptOut] = useState(false)
  const [templateId, setTemplateId] = useState('standard')
  const [templates, setTemplates] = useState([])

  const [currentJob, setCurrentJob] = useState(null)
  const [queue, setQueue] = useState([])
  const [result, setResult] = useState(null)
  const [activeTab, setActiveTab] = useState('preview')
  const [thinkingOpen, setThinkingOpen] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    getTemplates().then(setTemplates).catch(() => {})
    pollQueue()
  }, [])

  const pollQueue = useCallback(async () => {
    try {
      const status = await getQueueStatus()
      setCurrentJob(status.current)
      setQueue(status.queue)
    } catch {}
  }, [])

  const handleGenerate = async () => {
    if (!jobText.trim()) return setError('Please paste a job description')
    setError(null)
    setResult(null)

    try {
      const { job_id } = await startGeneration({
        job_text: jobText,
        user_notes: notes,
        generate_resume: genResume,
        generate_cover_letter: genCoverLetter,
        template_id: templateId,
        opt_out_ai_screening: optOut,
      })

      setCurrentJob({ id: job_id, status: 'queued', progress_message: '' })

      const unsub = subscribeToJob(job_id, async (data) => {
        if (data.status === 'complete') {
          const res = await getJobResult(job_id)
          setResult(res.result)
          setCurrentJob(null)
        } else if (data.status === 'failed') {
          setError(data.error || 'Generation failed')
          setCurrentJob(null)
        } else if (data.status !== 'heartbeat') {
          setCurrentJob((prev) => ({
            ...prev,
            status: data.status,
            progress_message: data.message || '',
            progress_pct: data.pct || 0,
          }))
        }
      })
    } catch (e) {
      setError(e.message)
    }
  }

  const handleAddToQueue = async () => {
    if (!jobText.trim()) return setError('Please paste a job description')
    setError(null)
    try {
      await startGeneration({
        job_text: jobText,
        user_notes: notes,
        generate_resume: genResume,
        generate_cover_letter: genCoverLetter,
        template_id: templateId,
        opt_out_ai_screening: optOut,
      })
      setJobText('')
      setNotes('')
      pollQueue()
    } catch (e) {
      setError(e.message)
    }
  }

  const isProcessing = currentJob != null

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <h2 className="text-xl font-semibold mb-4">Generate Application</h2>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Input */}
        <div className="lg:col-span-2 space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Job Description
            </label>
            <textarea
              className="w-full h-64 p-3 border border-gray-300 rounded-lg text-sm resize-y focus:ring-2 focus:ring-tailor-500 focus:border-transparent"
              placeholder="Paste the full job listing here…"
              value={jobText}
              onChange={(e) => setJobText(e.target.value)}
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Your Notes <span className="text-gray-400 font-normal">(optional)</span>
            </label>
            <textarea
              className="w-full h-24 p-3 border border-gray-300 rounded-lg text-sm resize-y focus:ring-2 focus:ring-tailor-500 focus:border-transparent"
              placeholder="E.g. 'Emphasize my NLP project', 'Startup tone', 'Don't mention Company X'…"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
              {error}
              <button onClick={() => setError(null)} className="ml-auto">
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          <div className="flex gap-3">
            <button
              onClick={handleGenerate}
              disabled={isProcessing || !jobText.trim()}
              className="flex items-center gap-2 px-5 py-2.5 bg-tailor-600 text-white rounded-lg font-medium text-sm hover:bg-tailor-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {isProcessing ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Play className="w-4 h-4" />
              )}
              {isProcessing ? 'Generating…' : 'Generate'}
            </button>

            <button
              onClick={handleAddToQueue}
              disabled={!jobText.trim()}
              className="flex items-center gap-2 px-4 py-2.5 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 transition-colors"
            >
              <Plus className="w-4 h-4" />
              Add to Queue
            </button>
          </div>

          {/* Progress bar */}
          {isProcessing && (
            <div className="bg-tailor-50 border border-tailor-200 rounded-lg p-4">
              <div className="flex items-center gap-2 text-sm text-tailor-700 mb-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                {STATUS_LABELS[currentJob.status] || currentJob.progress_message}
              </div>
              <div className="w-full bg-tailor-100 rounded-full h-2">
                <div
                  className="bg-tailor-500 h-2 rounded-full transition-all duration-500"
                  style={{ width: `${currentJob.progress_pct || 5}%` }}
                />
              </div>
            </div>
          )}
        </div>

        {/* Right: Controls + Queue */}
        <div className="space-y-4">
          {/* Output toggles */}
          <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-700">Output</h3>
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input type="checkbox" checked={genResume} onChange={(e) => setGenResume(e.target.checked)}
                className="rounded border-gray-300 text-tailor-600 focus:ring-tailor-500" />
              Generate Resume
            </label>
            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input type="checkbox" checked={genCoverLetter} onChange={(e) => setGenCoverLetter(e.target.checked)}
                className="rounded border-gray-300 text-tailor-600 focus:ring-tailor-500" />
              Generate Cover Letter
            </label>
            <label className="flex items-center gap-2 text-sm cursor-pointer text-gray-500">
              <input type="checkbox" checked={optOut} onChange={(e) => setOptOut(e.target.checked)}
                className="rounded border-gray-300 text-tailor-600 focus:ring-tailor-500" />
              Request human review (opt-out AI screening)
            </label>
          </div>

          {/* Template picker */}
          <div className="bg-white border border-gray-200 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Template</h3>
            <select
              value={templateId}
              onChange={(e) => setTemplateId(e.target.value)}
              className="w-full p-2 border border-gray-300 rounded-lg text-sm"
            >
              {templates.map((t) => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
            </select>
          </div>

          {/* Queue status */}
          {queue.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-lg p-4">
              <h3 className="text-sm font-semibold text-gray-700 mb-2">
                Queue ({queue.length})
              </h3>
              {queue.map((item) => (
                <div key={item.id} className="text-xs text-gray-500 py-1 border-b border-gray-100 last:border-0">
                  {item.job_text}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Results */}
      {result && (
        <div className="mt-8 border border-gray-200 rounded-lg bg-white">
          {/* Tabs */}
          <div className="flex border-b border-gray-200">
            {[
              { key: 'preview', icon: FileText, label: 'Preview' },
              { key: 'gaps', icon: BarChart3, label: 'Gap Analysis' },
              { key: 'ats', icon: Shield, label: 'ATS Scan' },
              { key: 'thinking', icon: Brain, label: 'AI Reasoning' },
              { key: 'outreach', icon: MessageSquare, label: 'Outreach' },
            ].map(({ key, icon: Icon, label }) => (
              <button
                key={key}
                onClick={() => setActiveTab(key)}
                className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                  activeTab === key
                    ? 'border-tailor-600 text-tailor-700'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                <Icon className="w-4 h-4" />
                {label}
              </button>
            ))}
          </div>

          <div className="p-6">
            {activeTab === 'preview' && <PreviewTab result={result} />}
            {activeTab === 'gaps' && <GapTab gaps={result.gap_analysis} />}
            {activeTab === 'ats' && <ATSTab scan={result.ats_scan} />}
            {activeTab === 'thinking' && <ThinkingTab log={result.thinking_log} />}
            {activeTab === 'outreach' && <OutreachTab text={result.outreach_suggestion} />}
          </div>
        </div>
      )}
    </div>
  )
}

function PreviewTab({ result }) {
  return (
    <div className="space-y-4">
      {result.resume_filename && (
        <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
          <div className="flex items-center gap-3">
            <FileText className="w-5 h-5 text-tailor-600" />
            <span className="text-sm font-medium">{result.resume_filename}</span>
          </div>
          <a
            href={`/exports/${result.resume_filename}`}
            download
            className="flex items-center gap-2 px-3 py-1.5 bg-tailor-600 text-white rounded-lg text-sm hover:bg-tailor-700"
          >
            <Download className="w-4 h-4" />
            Download
          </a>
        </div>
      )}
      {result.cover_letter_filename && (
        <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
          <div className="flex items-center gap-3">
            <FileCheck className="w-5 h-5 text-tailor-600" />
            <span className="text-sm font-medium">{result.cover_letter_filename}</span>
          </div>
          <a
            href={`/exports/${result.cover_letter_filename}`}
            download
            className="flex items-center gap-2 px-3 py-1.5 bg-tailor-600 text-white rounded-lg text-sm hover:bg-tailor-700"
          >
            <Download className="w-4 h-4" />
            Download
          </a>
        </div>
      )}
      {result.ai_flags?.length > 0 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <h4 className="text-sm font-semibold text-yellow-800 mb-2">AI Phrase Warnings</h4>
          {result.ai_flags.map((f, i) => (
            <div key={i} className="text-xs text-yellow-700 py-1">
              "{f.phrase}" → {f.suggestion}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function GapTab({ gaps }) {
  if (!gaps) return <p className="text-sm text-gray-500">No gap analysis available.</p>
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3 mb-4">
        <div className="text-2xl font-bold text-tailor-700">{gaps.coverage_score}%</div>
        <div className="text-sm text-gray-500">Keyword Coverage</div>
      </div>
      {gaps.matched?.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold text-green-700 mb-1">Matched Skills</h4>
          <div className="flex flex-wrap gap-2">
            {gaps.matched.map((g, i) => (
              <span key={i} className="px-2 py-1 bg-green-100 text-green-800 rounded text-xs">{g.skill}</span>
            ))}
          </div>
        </div>
      )}
      {gaps.partial?.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold text-yellow-700 mb-1">Partial Match (Bridgeable)</h4>
          {gaps.partial.map((g, i) => (
            <div key={i} className="text-xs text-gray-600 py-1">
              <span className="font-medium">{g.skill}:</span> {g.suggestion}
            </div>
          ))}
        </div>
      )}
      {gaps.missing?.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold text-red-700 mb-1">Missing</h4>
          {gaps.missing.map((g, i) => (
            <div key={i} className="text-xs text-gray-600 py-1">
              <span className="font-medium">{g.skill}:</span> {g.suggestion}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

function ATSTab({ scan }) {
  if (!scan) return <p className="text-sm text-gray-500">No ATS scan results.</p>
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <div className={`text-2xl font-bold ${scan.score >= 80 ? 'text-green-600' : scan.score >= 50 ? 'text-yellow-600' : 'text-red-600'}`}>
          {scan.score}/100
        </div>
        <div className="text-sm text-gray-500">ATS Score</div>
      </div>
      {scan.issues?.map((issue, i) => (
        <div key={i} className="flex items-start gap-2 text-sm text-red-700 bg-red-50 p-2 rounded">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
          {issue}
        </div>
      ))}
      {scan.warnings?.map((w, i) => (
        <div key={i} className="flex items-start gap-2 text-sm text-yellow-700 bg-yellow-50 p-2 rounded">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
          {w}
        </div>
      ))}
      {scan.passed?.map((p, i) => (
        <div key={i} className="flex items-center gap-2 text-sm text-green-700">
          <CheckCircle className="w-4 h-4" />
          {p}
        </div>
      ))}
    </div>
  )
}

function ThinkingTab({ log }) {
  return (
    <div className="max-h-96 overflow-y-auto">
      <pre className="text-xs text-gray-600 whitespace-pre-wrap font-mono leading-relaxed">
        {log || 'No reasoning log available.'}
      </pre>
    </div>
  )
}

function OutreachTab({ text }) {
  return (
    <div>
      <h4 className="text-sm font-semibold text-gray-700 mb-2">Suggested LinkedIn Outreach</h4>
      <div className="bg-gray-50 rounded-lg p-4 text-sm text-gray-700 whitespace-pre-wrap">
        {text || 'No outreach suggestion available. Make sure a company name was detected.'}
      </div>
      <p className="text-xs text-gray-400 mt-2">
        Tip: Referred candidates are 4× more likely to be hired. Use this as a starting point.
      </p>
    </div>
  )
}
