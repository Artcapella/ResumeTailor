import React, { useState, useEffect } from 'react'
import { Layout, Check } from 'lucide-react'
import { getTemplates } from '../utils/api'

export default function TemplatesPage() {
  const [templates, setTemplates] = useState([])
  const [selected, setSelected] = useState('standard')

  useEffect(() => {
    getTemplates().then(setTemplates).catch(() => {})
  }, [])

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <h2 className="text-xl font-semibold mb-4">Resume Templates</h2>
      <p className="text-sm text-gray-500 mb-6">
        All templates use single-column, ATS-friendly layouts with standard section headings,
        embedded fonts, and clean metadata. Choose one that matches the role you're targeting.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {templates.map((t) => (
          <div
            key={t.id}
            onClick={() => setSelected(t.id)}
            className={`border rounded-lg p-5 cursor-pointer transition-all ${
              selected === t.id
                ? 'border-tailor-500 bg-tailor-50 ring-2 ring-tailor-200'
                : 'border-gray-200 hover:border-gray-300 bg-white'
            }`}
          >
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <Layout className="w-5 h-5 text-tailor-600" />
                <h3 className="font-medium text-sm">{t.name}</h3>
              </div>
              {selected === t.id && (
                <Check className="w-5 h-5 text-tailor-600" />
              )}
            </div>
            <p className="text-xs text-gray-500 mt-2">{t.description}</p>
            <div className="flex gap-1 mt-3">
              {t.best_for?.map((tag) => (
                <span key={tag} className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-xs">
                  {tag.replace(/_/g, ' ')}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-8 bg-gray-50 border border-gray-200 rounded-lg p-4">
        <h3 className="text-sm font-semibold text-gray-700 mb-2">Custom Templates</h3>
        <p className="text-xs text-gray-500">
          Add your own HTML templates to the <code className="bg-gray-200 px-1 rounded">data/templates/</code> folder.
          Each template should use single-column layout with standard CSS. Avoid tables for layout,
          graphics, icons, multi-column designs, or any elements that break ATS parsing.
        </p>
      </div>
    </div>
  )
}
