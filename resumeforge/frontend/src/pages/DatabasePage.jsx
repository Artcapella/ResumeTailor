import React, { useState, useEffect, useCallback } from 'react'
import {
  Plus, Trash2, Save, Briefcase, FolderGit2, GraduationCap,
  Wrench, Award, Medal, Upload, User, Loader2, Check
} from 'lucide-react'
import {
  getAllExperience, createEntry, updateEntry, deleteEntry,
  getProfile, updateProfile, uploadLinkedInExport
} from '../utils/api'

const TABS = [
  { key: 'profile', label: 'Profile', icon: User },
  { key: 'work', label: 'Work Experience', icon: Briefcase },
  { key: 'projects', label: 'Projects', icon: FolderGit2 },
  { key: 'education', label: 'Education', icon: GraduationCap },
  { key: 'skills', label: 'Skills', icon: Wrench },
  { key: 'certs', label: 'Certifications', icon: Award },
  { key: 'accomplishments', label: 'Accomplishments', icon: Medal },
]

const EMPTY_ENTRIES = {
  work: { job_title: '', company: '', start_date: '', end_date: '', location: '', bullets: [''], technologies: [] },
  projects: { name: '', description: '', technologies: [], outcomes: [''], github_url: '', date: '' },
  education: { degree: '', institution: '', graduation_date: '', gpa: null, relevant_coursework: [], honors: [] },
  skills: { category: '', items: [] },
  certs: { name: '', issuer: '', date: '', credential_id: '' },
  accomplishments: { title: '', description: '', date: '', category: '' },
}

export default function DatabasePage() {
  const [activeTab, setActiveTab] = useState('profile')
  const [data, setData] = useState({})
  const [profile, setProfile] = useState({ full_name: '', email: '', phone: '', location: '', linkedin_url: '', github_url: '', website_url: '', summary: '' })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [savedMsg, setSavedMsg] = useState('')
  const [importing, setImporting] = useState(false)

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const [exp, prof] = await Promise.all([getAllExperience(), getProfile()])
      setData(exp)
      setProfile(prof)
    } catch (e) {
      console.error('Failed to load data:', e)
    }
    setLoading(false)
  }, [])

  useEffect(() => { refresh() }, [refresh])

  const flash = (msg) => {
    setSavedMsg(msg)
    setTimeout(() => setSavedMsg(''), 2000)
  }

  const handleSaveProfile = async () => {
    setSaving(true)
    try {
      await updateProfile(profile)
      flash('Profile saved')
    } catch (e) {
      flash('Error: ' + e.message)
    }
    setSaving(false)
  }

  const handleCreate = async (table) => {
    try {
      await createEntry(table, EMPTY_ENTRIES[table])
      await refresh()
      flash('Entry added')
    } catch (e) {
      flash('Error: ' + e.message)
    }
  }

  const handleUpdate = async (table, id, entry) => {
    setSaving(true)
    try {
      const clean = { ...entry }
      delete clean.id
      delete clean.doc_id
      await updateEntry(table, id, clean)
      flash('Saved')
    } catch (e) {
      flash('Error: ' + e.message)
    }
    setSaving(false)
  }

  const handleDelete = async (table, id) => {
    if (!confirm('Delete this entry?')) return
    try {
      await deleteEntry(table, id)
      await refresh()
      flash('Deleted')
    } catch (e) {
      flash('Error: ' + e.message)
    }
  }

  const handleLinkedInImport = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setImporting(true)
    try {
      const result = await uploadLinkedInExport(file)
      await refresh()
      flash(`Imported: ${JSON.stringify(result.counts)}`)
    } catch (err) {
      flash('Import failed: ' + err.message)
    }
    setImporting(false)
  }

  if (loading) {
    return (
      <div className="p-6 flex items-center gap-2 text-gray-500">
        <Loader2 className="w-4 h-4 animate-spin" /> Loading experience data…
      </div>
    )
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">Experience Database</h2>
        <div className="flex items-center gap-3">
          {savedMsg && (
            <span className="text-sm text-green-600 flex items-center gap-1">
              <Check className="w-3 h-3" /> {savedMsg}
            </span>
          )}
          <label className="flex items-center gap-2 px-3 py-2 border border-gray-300 rounded-lg text-sm cursor-pointer hover:bg-gray-50">
            <Upload className="w-4 h-4" />
            {importing ? 'Importing…' : 'Import LinkedIn'}
            <input type="file" accept=".zip" onChange={handleLinkedInImport} className="hidden" />
          </label>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-gray-200 mb-6 overflow-x-auto">
        {TABS.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            onClick={() => setActiveTab(key)}
            className={`flex items-center gap-2 px-3 py-2 text-sm font-medium border-b-2 whitespace-nowrap transition-colors ${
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

      {/* Profile tab */}
      {activeTab === 'profile' && (
        <div className="space-y-4 max-w-xl">
          {['full_name', 'email', 'phone', 'location', 'linkedin_url', 'github_url', 'website_url'].map((field) => (
            <div key={field}>
              <label className="block text-sm font-medium text-gray-700 mb-1 capitalize">
                {field.replace(/_/g, ' ')}
              </label>
              <input
                type="text"
                value={profile[field] || ''}
                onChange={(e) => setProfile({ ...profile, [field]: e.target.value })}
                className="w-full p-2 border border-gray-300 rounded-lg text-sm"
              />
            </div>
          ))}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Professional Summary</label>
            <textarea
              value={profile.summary || ''}
              onChange={(e) => setProfile({ ...profile, summary: e.target.value })}
              className="w-full h-24 p-2 border border-gray-300 rounded-lg text-sm"
              placeholder="Write a brief summary in YOUR words — the AI will refine, not replace this."
            />
          </div>
          <button onClick={handleSaveProfile} disabled={saving}
            className="flex items-center gap-2 px-4 py-2 bg-tailor-600 text-white rounded-lg text-sm hover:bg-tailor-700 disabled:opacity-50">
            <Save className="w-4 h-4" /> Save Profile
          </button>
        </div>
      )}

      {/* Data tabs */}
      {activeTab !== 'profile' && (
        <div className="space-y-4">
          <button onClick={() => handleCreate(activeTab)}
            className="flex items-center gap-2 px-3 py-2 border border-dashed border-gray-300 rounded-lg text-sm text-gray-600 hover:bg-gray-50 w-full justify-center">
            <Plus className="w-4 h-4" /> Add {activeTab.replace(/s$/, '')} entry
          </button>

          {(data[activeTab] || []).map((entry) => (
            <EntryCard
              key={entry.id || entry.doc_id}
              table={activeTab}
              entry={entry}
              onSave={(updated) => handleUpdate(activeTab, entry.id || entry.doc_id, updated)}
              onDelete={() => handleDelete(activeTab, entry.id || entry.doc_id)}
            />
          ))}

          {(data[activeTab] || []).length === 0 && (
            <p className="text-sm text-gray-400 text-center py-8">
              No entries yet. Click "Add" above or import from LinkedIn.
            </p>
          )}
        </div>
      )}
    </div>
  )
}

function EntryCard({ table, entry, onSave, onDelete }) {
  const [local, setLocal] = useState({ ...entry })
  const [dirty, setDirty] = useState(false)

  const set = (field, value) => {
    setLocal((prev) => ({ ...prev, [field]: value }))
    setDirty(true)
  }

  const setListItem = (field, index, value) => {
    const arr = [...(local[field] || [])]
    arr[index] = value
    set(field, arr)
  }

  const addListItem = (field) => {
    set(field, [...(local[field] || []), ''])
  }

  const removeListItem = (field, index) => {
    set(field, (local[field] || []).filter((_, i) => i !== index))
  }

  const fields = Object.keys(EMPTY_ENTRIES[table] || {})

  return (
    <div className="border border-gray-200 rounded-lg p-4 bg-white">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {fields.map((field) => {
          const val = local[field]

          // Array fields (bullets, technologies, outcomes, items, etc.)
          if (Array.isArray(EMPTY_ENTRIES[table][field])) {
            return (
              <div key={field} className="md:col-span-2">
                <label className="block text-xs font-medium text-gray-600 mb-1 capitalize">
                  {field.replace(/_/g, ' ')}
                </label>
                {(val || []).map((item, i) => (
                  <div key={i} className="flex gap-2 mb-1">
                    <input
                      type="text"
                      value={item}
                      onChange={(e) => setListItem(field, i, e.target.value)}
                      className="flex-1 p-1.5 border border-gray-200 rounded text-sm"
                      placeholder={field === 'bullets' ? 'Achievement with specific numbers…' : ''}
                    />
                    <button onClick={() => removeListItem(field, i)} className="text-gray-400 hover:text-red-500">
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                ))}
                <button onClick={() => addListItem(field)}
                  className="text-xs text-tailor-600 hover:text-tailor-700 mt-1">
                  + Add {field.replace(/_/g, ' ').replace(/s$/, '')}
                </button>
              </div>
            )
          }

          // Scalar fields
          return (
            <div key={field}>
              <label className="block text-xs font-medium text-gray-600 mb-1 capitalize">
                {field.replace(/_/g, ' ')}
              </label>
              <input
                type={field === 'gpa' ? 'number' : 'text'}
                value={val ?? ''}
                onChange={(e) => set(field, field === 'gpa' ? parseFloat(e.target.value) || null : e.target.value)}
                className="w-full p-1.5 border border-gray-200 rounded text-sm"
                step={field === 'gpa' ? '0.01' : undefined}
              />
            </div>
          )
        })}
      </div>

      <div className="flex items-center gap-2 mt-3 pt-3 border-t border-gray-100">
        <button onClick={() => onSave(local)} disabled={!dirty}
          className="flex items-center gap-1 px-3 py-1.5 bg-tailor-600 text-white rounded text-xs hover:bg-tailor-700 disabled:opacity-30">
          <Save className="w-3 h-3" /> Save
        </button>
        <button onClick={onDelete}
          className="flex items-center gap-1 px-3 py-1.5 text-red-600 border border-red-200 rounded text-xs hover:bg-red-50">
          <Trash2 className="w-3 h-3" /> Delete
        </button>
      </div>
    </div>
  )
}
