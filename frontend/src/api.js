/* =============================================
   CareerCraft AI — API Client
   Centralized fetch wrapper with auth management
   ============================================= */

const BASE_URL = 'http://localhost:8000';

// ── Token Management ──
export function getToken() {
  return localStorage.getItem('cc_token');
}

export function setToken(token) {
  localStorage.setItem('cc_token', token);
}

export function clearToken() {
  localStorage.removeItem('cc_token');
}

export function isLoggedIn() {
  return !!getToken();
}

// ── Auth Headers ──
function authHeaders() {
  const token = getToken();
  return token ? { 'Authorization': `Bearer ${token}` } : {};
}

// ── Generic JSON Request ──
async function request(path, opts = {}) {
  const url = `${BASE_URL}${path}`;
  const headers = { ...authHeaders(), ...opts.headers };

  const config = {
    method: opts.method || 'GET',
    headers,
  };

  if (opts.body) {
    if (opts.body instanceof FormData) {
      config.body = opts.body;
      // Don't set Content-Type for FormData — browser sets it with boundary
    } else {
      headers['Content-Type'] = 'application/json';
      config.body = JSON.stringify(opts.body);
    }
  }

  config.headers = headers;

  const res = await fetch(url, config);
  const text = await res.text();

  let data;
  try {
    data = JSON.parse(text);
  } catch {
    data = text;
  }

  if (!res.ok) {
    const msg = typeof data === 'object' ? (data.detail || JSON.stringify(data)) : data;
    throw new Error(msg);
  }

  return data;
}

// ── Auth Endpoints ──
export async function login(email, password) {
  // Backend expects OAuth2 form data
  const formData = new URLSearchParams();
  formData.append('username', email);
  formData.append('password', password);

  const res = await fetch(`${BASE_URL}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: formData,
  });

  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Login failed');

  setToken(data.access_token);
  return data;
}

export async function signup(name, email, password) {
  return request('/auth/signup', {
    method: 'POST',
    body: { name, email, password },
  });
}

export async function forgotPassword(email) {
  return request('/auth/forgot-password', {
    method: 'POST',
    body: { email },
  });
}

export async function resetPassword(token, newPassword) {
  return request('/auth/reset-password', {
    method: 'POST',
    body: { token, new_password: newPassword },
  });
}

// ── Resume Endpoints ──
export async function uploadResume(file) {
  const formData = new FormData();
  formData.append('file', file);

  return request('/resume/upload', {
    method: 'POST',
    body: formData,
  });
}

export async function listResumes() {
  return request('/resume/list');
}

export async function deleteResume(id) {
  return request(`/resume/${id}`, {
    method: 'DELETE',
  });
}

// ── Job Description Endpoints ──
export async function parseJob(title, company, location, description) {
  return request('/job/parse', {
    method: 'POST',
    body: { title, company, location, description },
  });
}

export async function listJobs() {
  return request('/job/list');
}

export async function deleteJob(id) {
  return request(`/job/${id}`, {
    method: 'DELETE',
  });
}

// ── Gap Analysis ──
export async function analyzeGap(resumeId, jobId) {
  return request('/gap-analysis/analyze', {
    method: 'POST',
    body: { resume_id: resumeId, job_id: jobId },
  });
}

// ── Study Materials ──
export async function generateStudyPlan(matchId) {
  return request('/materials/plan', {
    method: 'POST',
    body: { match_id: matchId },
  });
}

export async function recommendSkill(skill) {
  return request(`/materials/recommend?skill=${encodeURIComponent(skill)}`);
}

// ── Cover Letter ──
export async function generateCoverLetter(resumeId, jobId, tone) {
  return request('/cover-letter/generate', {
    method: 'POST',
    body: { resume_id: resumeId, job_id: jobId, tone },
  });
}

// ── Interview ──
export async function startInterview(resumeId, jobId, interviewType, difficulty = 'medium') {
  return request('/interview/start', {
    method: 'POST',
    body: { resume_id: resumeId, job_id: jobId, interview_type: interviewType, difficulty },
  });
}

export async function submitAnswer(interviewId, userAnswer) {
  return request('/interview/submit_answer', {
    method: 'POST',
    body: { interview_id: interviewId, user_answer: userAnswer },
  });
}

export async function endInterview(interviewId) {
  return request('/interview/end', {
    method: 'POST',
    body: { interview_id: interviewId },
  });
}

// ── LinkedIn ──
export async function optimizeLinkedIn(jobId, headline, about, experience) {
  return request('/linkedin/optimize', {
    method: 'POST',
    body: { job_id: jobId, headline, about, experience },
  });
}
