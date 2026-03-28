/**
 * API client for ResumeForge backend.
 */
const BASE = '/api';

async function request(path, options = {}) {
  const resp = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || err.error || `HTTP ${resp.status}`);
  }
  return resp.json();
}

// ── Health ──────────────────────────────────────────────────────────
export const checkHealth = () => request('/health');

// ── Generation ──────────────────────────────────────────────────────
export const startGeneration = (data) =>
  request('/generate', { method: 'POST', body: JSON.stringify(data) });

export const getQueueStatus = () => request('/queue');
export const getJobStatus = (jobId) => request(`/queue/${jobId}`);
export const getJobResult = (jobId) => request(`/queue/${jobId}/result`);
export const cancelJob = (jobId) => request(`/queue/${jobId}`, { method: 'DELETE' });

export function subscribeToJob(jobId, onMessage) {
  const es = new EventSource(`${BASE}/queue/${jobId}/stream`);
  es.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
    if (data.status === 'complete' || data.status === 'failed') {
      es.close();
    }
  };
  es.onerror = () => {
    es.close();
  };
  return () => es.close();
}

// ── Experience DB ───────────────────────────────────────────────────
export const getAllExperience = () => request('/experience/');
export const getExperience = (table) => request(`/experience/${table}`);
export const createEntry = (table, data) =>
  request(`/experience/${table}`, { method: 'POST', body: JSON.stringify(data) });
export const updateEntry = (table, id, data) =>
  request(`/experience/${table}/${id}`, { method: 'PUT', body: JSON.stringify(data) });
export const deleteEntry = (table, id) =>
  request(`/experience/${table}/${id}`, { method: 'DELETE' });
export const getProfile = () => request('/experience/profile/info');
export const updateProfile = (data) =>
  request('/experience/profile/info', { method: 'PUT', body: JSON.stringify(data) });

// ── Templates ───────────────────────────────────────────────────────
export const getTemplates = () => request('/templates/');

// ── Settings ────────────────────────────────────────────────────────
export const getSettings = () => request('/settings/');
export const updateSettings = (data) =>
  request('/settings/', { method: 'PUT', body: JSON.stringify(data) });
export const setLinkedInUrl = (url) =>
  request('/settings/linkedin-url', { method: 'PUT', body: JSON.stringify({ url }) });

// File uploads use FormData — no JSON content-type
export async function uploadResume(file) {
  const fd = new FormData();
  fd.append('file', file);
  const resp = await fetch(`${BASE}/settings/resume`, { method: 'POST', body: fd });
  if (!resp.ok) throw new Error('Upload failed');
  return resp.json();
}

export async function uploadLinkedInExport(file) {
  const fd = new FormData();
  fd.append('file', file);
  const resp = await fetch(`${BASE}/experience/import/linkedin`, { method: 'POST', body: fd });
  if (!resp.ok) throw new Error('Import failed');
  return resp.json();
}

// ── ATS Scan ────────────────────────────────────────────────────────
export async function scanPdf(file) {
  const fd = new FormData();
  fd.append('file', file);
  const resp = await fetch(`${BASE}/scan/pdf`, { method: 'POST', body: fd });
  if (!resp.ok) throw new Error('Scan failed');
  return resp.json();
}

export const scanText = (text) =>
  request('/scan/text', { method: 'POST', body: JSON.stringify({ text }) });

export const scanGenerated = (filename) =>
  request(`/scan/generated/${filename}`, { method: 'POST' });
