import React, { useState } from 'react'
import {
  Scissors, Database, Layout, Settings, Play, Search,
  FileText, Shield, Brain, Zap, AlertTriangle, CheckCircle,
  ChevronDown, ChevronUp, Cpu, Globe, Eye
} from 'lucide-react'

const sections = [
  {
    icon: Scissors,
    title: 'Generate',
    color: 'tailor',
    summary: 'The main workflow — paste a job listing and get a tailored resume and cover letter.',
    details: [
      {
        heading: 'Job Description input',
        body: 'Paste the full job listing here — the more complete, the better. The AI reads every word to extract required skills, seniority signals, company name, keywords the ATS will scan for, and subtle clues about what the team actually cares about.'
      },
      {
        heading: 'Your Notes field',
        body: 'Override or guide the AI. Examples: "emphasize the NLP project", "they want someone who can mentor juniors", "don\'t mention Company X". These notes are injected directly into the generation prompt and followed literally.'
      },
      {
        heading: 'Generate vs Add to Queue',
        body: '"Generate" starts immediately and you watch it run in real time. "Add to Queue" queues the job so you can paste multiple listings and let them run back-to-back — useful for batch applying. The queue processes one at a time since each job uses significant GPU/CPU.'
      },
      {
        heading: 'Resume / Cover Letter toggles',
        body: 'Uncheck either to skip generating it. Skipping the cover letter cuts generation time roughly in half. If a company says cover letters are optional, skip it — most ATS systems ignore them anyway.'
      },
      {
        heading: 'Request human review (opt-out AI screening)',
        body: 'Adds a polite note to the cover letter requesting human review of your application. This is a niche technique — some companies honor it, most don\'t. Leave it off unless you specifically want it.'
      },
    ]
  },
  {
    icon: Brain,
    title: 'The Generation Pipeline',
    color: 'purple',
    summary: 'What the AI actually does between clicking Generate and getting your PDF — 12 steps run in order.',
    details: [
      {
        heading: '1. Analyze job description',
        body: 'The LLM reads the full JD and extracts structured data: company name, exact role title, required vs. preferred skills, ATS keywords, team context, and seniority level. This uses low temperature (0.3) for factual accuracy, not creativity.'
      },
      {
        heading: '2. Research the company',
        body: 'DuckDuckGo searches for the company\'s engineering culture, tech stack, recent news, and interview experiences. Results are summarized by the LLM to cut noise. This gives the resume context — knowing a company runs on AWS vs. Azure changes which skills to emphasize.'
      },
      {
        heading: '3. Detect hiring persona',
        body: 'Based on the JD language and company research, the AI classifies who is most likely reading your resume: a technical auditor, startup founder, corporate VP, hiring manager, or recruiter. Each persona gets different emphasis — a founder wants "shipped fast and owned the stack", a corporate VP wants "reduced costs by $X".'
      },
      {
        heading: '4. Match your experience',
        body: 'Every entry in your Experience Database is scored against the JD keywords. The highest-matching work history, projects, skills, and certifications are selected and ranked. Only the most relevant content gets passed to the LLM — not your entire history.'
      },
      {
        heading: '5. Gap analysis',
        body: 'The AI compares the JD\'s required skills against your matched experience and categorizes each skill as matched, partial (you have adjacent experience), or missing. For partial gaps, it suggests framing language — e.g., "Azure Functions → serverless architecture experience".'
      },
      {
        heading: '6–7. Generate and humanize',
        body: 'The resume JSON is generated first with keyword optimization, then immediately passed through a separate humanizer prompt that strips AI-sounding language while keeping your keywords intact. These are two separate LLM calls by design — trying to do both at once degrades quality.'
      },
      {
        heading: '8–9. Render and sanitize the PDF',
        body: 'ReportLab builds a single-column PDF using only standard elements (no tables for layout). Metadata is then overwritten to look like a Microsoft Word document — creator, producer, timestamps. Invisible Unicode characters that LLMs sometimes embed are also stripped.'
      },
      {
        heading: '10. ATS compatibility scan',
        body: 'The finished PDF is scanned: Can text be extracted? Are standard headings present? Is contact info in the body? Is the file under 2 MB? Does metadata contain any AI tool names? Are there remaining AI-flagged phrases? This gives you a 0–100 score with specific issues to fix.'
      },
    ]
  },
  {
    icon: Database,
    title: 'Experience Database',
    color: 'green',
    summary: 'Your permanent skills and experience library — the AI draws from this, not from a resume file.',
    details: [
      {
        heading: 'Why a database instead of uploading a resume?',
        body: 'A flat resume file can\'t be queried. The database lets the AI pick the most relevant entries for each specific job, rather than including everything. It also lets you store more than fits on one resume — your full career history, all projects, every certification — and the AI selects the best subset each time.'
      },
      {
        heading: 'Profile tab',
        body: 'Your name, email, phone, LinkedIn, GitHub — this is what appears in the resume header. Fill this out before generating your first resume or you\'ll get a headerless PDF.'
      },
      {
        heading: 'Work Experience bullets',
        body: 'Write these in YOUR words, not polished resume language. The AI will refine the phrasing but it will not invent facts. "Built the data pipeline that cut reporting time from 2 days to 4 hours" is better input than "Responsible for data engineering." Specific numbers matter — they\'re what the AI uses to construct quantified achievement bullets.'
      },
      {
        heading: 'Technologies field on work entries',
        body: 'This is used for keyword matching. If a JD requires "Spark" and you have it listed here, that work entry scores higher and gets included in the generation context. Be thorough — list the specific versions and tools you actually used.'
      },
      {
        heading: 'LinkedIn import',
        body: 'Go to LinkedIn → Settings → Data Privacy → Get a copy of your data, request a ZIP export, then upload it here. This auto-populates work history, education, skills, and certifications. Treat it as a starting point — LinkedIn descriptions are usually weak and need rewriting in the bullets.'
      },
    ]
  },
  {
    icon: Shield,
    title: 'ATS Scanner',
    color: 'amber',
    summary: 'Validates your resume PDF against common Applicant Tracking System requirements before you submit.',
    details: [
      {
        heading: 'What is an ATS?',
        body: 'Most companies (nearly all large ones) use software to parse resumes before a human sees them. The system extracts your text, scores keyword matches, and may reject applications before any human review. A beautifully designed PDF can score zero if the ATS can\'t read it.'
      },
      {
        heading: 'Text extractability check',
        body: 'The most critical check. If your PDF was created from an image scan or uses certain fonts, no text can be extracted. An ATS would see a blank resume. ResumeTailor\'s generated PDFs always pass this — but if you\'re scanning an existing resume, this is the first thing to verify.'
      },
      {
        heading: 'Standard headings check',
        body: 'ATS systems look for specific section names: "Experience", "Education", "Skills", "Projects". Creative headings like "My Journey" or "What I\'ve Built" will not be recognized. ResumeTailor always uses standard headings.'
      },
      {
        heading: 'Metadata cleanliness check',
        body: 'Some ATS systems and HR tools inspect PDF metadata. If the Creator field says "ChatGPT" or "Anthropic", it will be immediately flagged. ResumeTailor overwrites all metadata to appear as a Microsoft Word document.'
      },
      {
        heading: 'AI phrase detection',
        body: 'Certain words are statistically associated with AI-generated text — "realm", "intricate", "spearheaded", "leveraged", "cutting-edge". The scanner flags these at two severity levels. High-severity phrases (Stanford-identified) are treated as issues; medium ones are warnings.'
      },
    ]
  },
  {
    icon: Layout,
    title: 'Templates',
    color: 'blue',
    summary: 'Pre-built resume layouts — all ATS-safe, all single-column. Choose based on role type.',
    details: [
      {
        heading: 'Why all templates are single-column',
        body: 'Multi-column layouts look polished but break ATS parsing. When a resume has two columns, most ATS software reads across both columns left-to-right, producing scrambled text like "Jan 2022 Software Engineer Python Django Jan 2021". Single column is the only safe format for ATS submission.'
      },
      {
        heading: 'Standard ATS template',
        body: 'The default. Conservative, clean, maximally compatible. Use this for any corporate or enterprise job, any company where you don\'t know the culture, or any role where you want zero risk of formatting issues.'
      },
      {
        heading: 'Technical / DS-ML template',
        body: 'Puts Skills and Projects sections higher on the page — better for data science, ML, and engineering roles where tools and portfolio work matter more than just job titles.'
      },
      {
        heading: 'Startup Focused template',
        body: 'Slightly more compact, emphasizes impact metrics and cross-functional scope. Better for early-stage companies where they want to see that you can wear multiple hats.'
      },
      {
        heading: 'Academic CV template',
        body: 'Longer format with Publications, Teaching, and Research sections. Use for academic positions, research labs, and PhD-adjacent roles. This one is intentionally not ATS-optimized — academic hiring processes are human-reviewed.'
      },
    ]
  },
  {
    icon: Cpu,
    title: 'The AI Model (Qwen3-8B)',
    color: 'slate',
    summary: 'Everything runs locally on your machine — no data leaves, no API costs, no rate limits.',
    details: [
      {
        heading: 'Why local?',
        body: 'Your resume contains sensitive career data. Running it through an external API means it could be used for training, stored on their servers, or logged. Running Qwen3-8B locally through Ollama means your data never leaves your machine.'
      },
      {
        heading: 'Thinking mode',
        body: 'Qwen3 supports a built-in chain-of-thought reasoning mode where it wraps its reasoning in <think>…</think> tags before giving the final answer. ResumeTailor uses this for job analysis, gap analysis, and resume generation. You can read the AI\'s reasoning in the "AI Reasoning" tab after each generation.'
      },
      {
        heading: 'Why 8B parameters?',
        body: 'Qwen3-8B runs on most consumer GPUs (8 GB VRAM) and on CPU-only machines (slower but functional). Larger models produce better output but require professional GPUs. 8B hits the sweet spot of quality vs. accessibility for this use case.'
      },
      {
        heading: 'Generation time expectations',
        body: 'On a mid-range GPU, expect 3–8 minutes per full generation (resume + cover letter). On CPU only, 15–30 minutes. Most of that time is the resume generation step — the analysis and search steps are fast. You can queue multiple jobs and walk away.'
      },
      {
        heading: 'Model storage location',
        body: 'By default Ollama stores models in C:\\Users\\<you>\\.ollama. Set the environment variable OLLAMA_MODELS=D:\\ollama_models before starting Ollama to store on a different drive. The qwen3:8b model is about 5 GB.'
      },
    ]
  },
  {
    icon: Globe,
    title: 'Web Search (Company Research)',
    color: 'teal',
    summary: 'DuckDuckGo is used to research companies before generating your resume — no API key needed.',
    details: [
      {
        heading: 'What gets searched',
        body: 'Four searches run per generation: company engineering culture and values, tech stack and ML tools, recent news (2025–2026), and Glassdoor data scientist interview experiences. Results are capped at 3 results each to stay within rate limits.'
      },
      {
        heading: 'Why this matters',
        body: 'Knowing a company recently switched from TensorFlow to JAX, or just went through layoffs, or just raised a Series C changes what you emphasize. The research gets summarized by the LLM and fed into the resume prompt as context.'
      },
      {
        heading: 'Rate limiting and caching',
        body: 'Searches are cached per company name within a session, so if you apply to two roles at the same company in one session, the second generation reuses the first search. A 0.5-second delay between searches avoids triggering DuckDuckGo rate limiting.'
      },
      {
        heading: 'When search fails',
        body: 'If DuckDuckGo is unreachable or the company name isn\'t recognized, the generation continues without company context. The resume will still be well-tailored to the JD — it just won\'t have the additional cultural/news context.'
      },
    ]
  },
  {
    icon: Eye,
    title: 'AI Phrase Detection & Humanizer',
    color: 'rose',
    summary: 'Automatically detects and removes language that flags a resume as AI-generated.',
    details: [
      {
        heading: 'Why this matters',
        body: 'Many companies now use AI detection tools on resumes. Beyond automated scanning, experienced recruiters recognize AI-generated text on sight. Phrases like "spearheaded", "leveraged", "cutting-edge", and "realm" are so statistically overrepresented in AI output that they function as red flags.'
      },
      {
        heading: 'High-severity vs medium-severity flags',
        body: 'High-severity phrases (realm, intricate, showcasing, pivotal, delve) were identified by Stanford researchers as the strongest LLM discriminators — a human almost never writes "delve" in a professional context. Medium-severity includes corporate jargon that sounds AI-ish but is also used by humans.'
      },
      {
        heading: 'The humanizer pass',
        body: 'After the resume is generated, a second separate LLM call reviews it specifically for unnatural phrasing. It varies sentence length, replaces jargon with plain language, and adds casual connectors ("which meant", "so I"). Keywords are preserved — only the surrounding phrasing changes.'
      },
      {
        heading: 'Non-round numbers',
        body: 'The generation prompt explicitly instructs the AI to use non-round numbers: "47%" instead of "50%", "1,847 users" instead of "2,000 users". Round numbers look fabricated. Specific numbers look like you actually measured something.'
      },
    ]
  },
]

const colorMap = {
  tailor: { bg: 'bg-tailor-50', border: 'border-tailor-200', icon: 'text-tailor-600', heading: 'text-tailor-700', badge: 'bg-tailor-100 text-tailor-700' },
  purple: { bg: 'bg-purple-50', border: 'border-purple-200', icon: 'text-purple-600', heading: 'text-purple-700', badge: 'bg-purple-100 text-purple-700' },
  green:  { bg: 'bg-green-50',  border: 'border-green-200',  icon: 'text-green-600',  heading: 'text-green-700',  badge: 'bg-green-100 text-green-700'  },
  amber:  { bg: 'bg-amber-50',  border: 'border-amber-200',  icon: 'text-amber-600',  heading: 'text-amber-700',  badge: 'bg-amber-100 text-amber-700'  },
  blue:   { bg: 'bg-blue-50',   border: 'border-blue-200',   icon: 'text-blue-600',   heading: 'text-blue-700',   badge: 'bg-blue-100 text-blue-700'   },
  slate:  { bg: 'bg-slate-50',  border: 'border-slate-200',  icon: 'text-slate-600',  heading: 'text-slate-700',  badge: 'bg-slate-100 text-slate-700'  },
  teal:   { bg: 'bg-teal-50',   border: 'border-teal-200',   icon: 'text-teal-600',   heading: 'text-teal-700',   badge: 'bg-teal-100 text-teal-700'   },
  rose:   { bg: 'bg-rose-50',   border: 'border-rose-200',   icon: 'text-rose-600',   heading: 'text-rose-700',   badge: 'bg-rose-100 text-rose-700'   },
}

function SectionCard({ section }) {
  const [open, setOpen] = useState(false)
  const c = colorMap[section.color]
  const Icon = section.icon

  return (
    <div className={`border rounded-xl overflow-hidden ${c.border}`}>
      <button
        onClick={() => setOpen(!open)}
        className={`w-full flex items-start gap-4 p-5 text-left ${c.bg} hover:brightness-95 transition-all`}
      >
        <div className={`mt-0.5 shrink-0 ${c.icon}`}>
          <Icon className="w-5 h-5" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <h3 className={`font-semibold text-sm ${c.heading}`}>{section.title}</h3>
            {open ? <ChevronUp className="w-4 h-4 text-gray-400 shrink-0" /> : <ChevronDown className="w-4 h-4 text-gray-400 shrink-0" />}
          </div>
          <p className="text-sm text-gray-600 mt-1">{section.summary}</p>
        </div>
      </button>

      {open && (
        <div className="divide-y divide-gray-100 bg-white">
          {section.details.map((d, i) => (
            <div key={i} className="px-5 py-4">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">{d.heading}</p>
              <p className="text-sm text-gray-700 leading-relaxed">{d.body}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function InfoPage() {
  return (
    <div className="p-6 max-w-3xl mx-auto">
      <div className="mb-8">
        <h2 className="text-xl font-semibold flex items-center gap-2 mb-2">
          How ResumeTailor Works
        </h2>
        <p className="text-sm text-gray-500 leading-relaxed">
          Click any section to expand it. This page explains what each part of the app does,
          why it works that way, and what you should know to get the best results.
        </p>
      </div>

      <div className="space-y-3">
        {sections.map((s) => (
          <SectionCard key={s.title} section={s} />
        ))}
      </div>

      <div className="mt-8 bg-gray-50 border border-gray-200 rounded-xl p-5">
        <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
          <Zap className="w-4 h-4 text-amber-500" /> Quick-start checklist
        </h3>
        <div className="space-y-2 text-sm text-gray-600">
          {[
            'Fill out your Profile (name, email, phone) in the Experience tab',
            'Add at least 1–2 Work Experience entries with specific achievement bullets',
            'Add your Skills grouped by category',
            'Confirm Ollama is running and the model is loaded (green dot in sidebar)',
            'Paste a job listing and click Generate',
            'Check the ATS Scan tab — fix any red issues before submitting',
          ].map((item, i) => (
            <div key={i} className="flex items-start gap-2">
              <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 shrink-0" />
              <span>{item}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
