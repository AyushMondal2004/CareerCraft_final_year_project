/* =============================================
   CareerCraft AI — Job Description Page
   ============================================= */

import { parseJob, listJobs, deleteJob, isLoggedIn } from '../api.js';
import { state } from '../state.js';
import { renderAuthGate } from './resume.js';
import { navigateTo } from '../router.js';

export function renderJobPage(container) {
  if (!isLoggedIn()) {
    container.innerHTML = renderAuthGate('Job Description');
    return;
  }

  const existingJob = state.get('jobData');
  const existingId = state.get('jobId');

  container.innerHTML = `
    <div class="page-bg">
      <div class="page-bg-orb page-bg-orb-1"></div>
      <div class="page-bg-orb page-bg-orb-2"></div>
    </div>

    <div class="page-container">
      <div class="page-header">
        <div class="page-step-badge">Step 2 of 3</div>
        <h1 class="text-headline page-title">
          <span class="page-title-icon">💼</span>
          Job Description
        </h1>
        <p class="text-body-lg page-subtitle">Paste the job listing and our AI will extract required skills, tools, and qualifications.</p>
      </div>

      <div class="page-content-grid">
        <!-- Input Card -->
        <div class="jd-input-card glass">
          <form id="jd-form" class="auth-form">
            <div class="form-row">
              <div class="form-group form-group-half">
                <label class="form-label" for="jd-title">Job Title</label>
                <div class="input-wrap">
                  <span class="input-icon">💼</span>
                  <input type="text" id="jd-title" class="form-input" placeholder="e.g. Backend Developer" value="${existingJob?.title || ''}" required />
                </div>
              </div>
              <div class="form-group form-group-half">
                <label class="form-label" for="jd-company">Company</label>
                <div class="input-wrap">
                  <span class="input-icon">🏢</span>
                  <input type="text" id="jd-company" class="form-input" placeholder="e.g. Tech Corp" value="${existingJob?.company || ''}" required />
                </div>
              </div>
            </div>

            <div class="form-group">
              <label class="form-label" for="jd-location">Location</label>
              <div class="input-wrap">
                <span class="input-icon">📍</span>
                <input type="text" id="jd-location" class="form-input" placeholder="e.g. Remote, Bangalore, NYC" value="${existingJob?.location || ''}" />
              </div>
            </div>

            <div class="form-group">
              <label class="form-label" for="jd-description">Job Description</label>
              <div class="textarea-wrap">
                <textarea id="jd-description" class="form-textarea" rows="10" placeholder="Paste the full job description here..." required>${existingJob?.description || ''}</textarea>
                <div class="textarea-count" id="jd-char-count">0 characters</div>
              </div>
            </div>

            <button type="submit" class="btn btn-primary btn-lg btn-full" id="jd-submit">
              <span class="btn-icon">🤖</span> Parse Job Description
            </button>
            <div class="form-message" id="jd-msg"></div>
          </form>
        </div>

        <!-- Results Card -->
        <div class="result-card glass" id="jd-result-card" style="display:${existingJob ? 'block' : 'none'};">
          <div class="result-header">
            <div class="result-icon-success">✅</div>
            <h3 class="text-title">Job Parsed Successfully</h3>
          </div>

          <div class="result-body" id="jd-result-body">
            ${existingJob ? renderJobResults(existingJob, existingId) : ''}
          </div>

          <div class="result-actions">
            ${state.get('resumeId')
              ? `<a href="#/gap" class="btn btn-primary btn-lg btn-full">
                   <span class="btn-icon">📊</span> Next: Gap Analysis →
                 </a>`
              : `<a href="#/resume" class="btn btn-outline btn-lg btn-full">
                   <span class="btn-icon">📄</span> Upload Resume First
                 </a>`
            }
          </div>
        </div>

        <!-- Previous Jobs -->
        <div class="history-section" id="job-history">
          <div class="history-header">
            <h3 class="history-title">💼 Previous Job Descriptions</h3>
            <span class="history-loading" id="job-history-loading">Loading...</span>
          </div>
          <div class="history-list" id="job-history-list"></div>
        </div>
      </div>
    </div>
  `;

  bindJobEvents(container);
  loadJobHistory(container);
}

function renderJobResults(data, id) {
  const skills = data.required_skills || [];

  return `
    <div class="result-field">
      <span class="result-field-label">Job Title</span>
      <span class="result-field-value">${data.title || '—'}</span>
    </div>
    <div class="result-field">
      <span class="result-field-label">Company</span>
      <span class="result-field-value">${data.company || '—'}</span>
    </div>
    <div class="result-field result-field-full">
      <span class="result-field-label">Required Skills (${skills.length})</span>
      <div class="result-skills">
        ${skills.map(s => `<span class="skill-tag skill-tag-required">${s}</span>`).join('')}
      </div>
    </div>
  `;
}

function bindJobEvents(container) {
  const form = container.querySelector('#jd-form');
  const msg = container.querySelector('#jd-msg');
  const btn = container.querySelector('#jd-submit');
  const textarea = container.querySelector('#jd-description');
  const charCount = container.querySelector('#jd-char-count');
  const resultCard = container.querySelector('#jd-result-card');
  const resultBody = container.querySelector('#jd-result-body');

  // Character count
  textarea.addEventListener('input', () => {
    charCount.textContent = `${textarea.value.length} characters`;
  });
  // Init count
  charCount.textContent = `${textarea.value.length} characters`;

  // Submit
  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const title = container.querySelector('#jd-title').value.trim();
    const company = container.querySelector('#jd-company').value.trim();
    const location = container.querySelector('#jd-location').value.trim();
    const description = textarea.value.trim();

    if (!title || !company || !description) {
      return showMsg(msg, 'Please fill in title, company, and description', 'error');
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Analyzing...';

    try {
      const data = await parseJob(title, company, location, description);

      const jobData = {
        title,
        company,
        location,
        description,
        required_skills: data.required_skills || [],
      };

      state.set('jobId', data.id);
      state.set('jobData', jobData);

      // Show results
      resultBody.innerHTML = renderJobResults(jobData, data.id);

      // Update the next action button based on resume state
      const actionsDiv = resultCard.querySelector('.result-actions');
      if (state.get('resumeId')) {
        actionsDiv.innerHTML = `
          <a href="#/gap" class="btn btn-primary btn-lg btn-full">
            <span class="btn-icon">📊</span> Next: Gap Analysis →
          </a>
        `;
      } else {
        actionsDiv.innerHTML = `
          <a href="#/resume" class="btn btn-outline btn-lg btn-full">
            <span class="btn-icon">📄</span> Upload Resume First
          </a>
        `;
      }

      resultCard.style.display = 'block';
      resultCard.style.animation = 'slide-up 0.5s var(--ease-out) both';
      showMsg(msg, 'Job description parsed successfully!', 'success');

    } catch (err) {
      showMsg(msg, `Failed: ${err.message}`, 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span class="btn-icon">🤖</span> Parse Job Description';
    }
  });
}

function showMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = `form-message ${type}`;
  el.style.display = 'block';
  if (type === 'success') {
    setTimeout(() => { el.style.display = 'none'; }, 5000);
  }
}

async function loadJobHistory(container) {
  const listEl = container.querySelector('#job-history-list');
  const loadingEl = container.querySelector('#job-history-loading');

  try {
    const jobs = await listJobs();
    if (loadingEl) loadingEl.style.display = 'none';

    if (!jobs || jobs.length === 0) {
      listEl.innerHTML = '<p class="history-empty">No previous job descriptions found.</p>';
      return;
    }

    listEl.innerHTML = jobs.map(j => {
      const date = j.created_at ? new Date(j.created_at).toLocaleDateString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric',
      }) : '';
      const skillCount = (j.required_skills || []).length;
      const isActive = state.get('jobId') === j.id;

      return `
        <div class="history-card ${isActive ? 'history-card-active' : ''}" data-id="${j.id}" data-title="${escapeAttr(j.title)}" data-company="${escapeAttr(j.company)}" data-location="${escapeAttr(j.location)}" data-skills='${JSON.stringify(j.required_skills || [])}'>
          <div class="history-card-icon">💼</div>
          <div class="history-card-info">
            <span class="history-card-title">${escapeHtml(j.title)}${j.company ? ' @ ' + escapeHtml(j.company) : ''}</span>
            <span class="history-card-meta">
              ${j.location ? escapeHtml(j.location) + ' · ' : ''}${skillCount} skills${date ? ' · ' + date : ''}
            </span>
          </div>
          <div class="history-card-actions">
            ${isActive ? '<span class="history-active-badge">Active</span>' : '<button class="btn btn-outline btn-sm history-use-btn">Use</button>'}
            <button class="btn btn-outline btn-sm history-delete-btn" title="Delete Job Description">🗑️</button>
          </div>
        </div>
      `;
    }).join('');

    // Bind click for Use
    listEl.querySelectorAll('.history-use-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const card = e.target.closest('.history-card');
        const id = card.dataset.id;
        const title = card.dataset.title;
        const company = card.dataset.company;
        const location = card.dataset.location;
        let skills = [];
        try { skills = JSON.parse(card.dataset.skills); } catch {}

        state.set('jobId', id);
        state.set('jobData', { title, company, location, required_skills: skills });

        navigateTo('/job');
      });
    });

    // Bind click for Delete
    listEl.querySelectorAll('.history-delete-btn').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        e.stopPropagation();
        const card = e.target.closest('.history-card');
        const id = card.dataset.id;
        const title = card.dataset.title;
        const company = card.dataset.company;
        const displayTitle = company ? `${title} @ ${company}` : title;

        if (confirm(`Are you sure you want to delete the job description "${displayTitle}"?`)) {
          try {
            await deleteJob(id);
            if (state.get('jobId') === id) {
              state.set('jobId', null);
              state.set('jobData', null);
            }
            navigateTo('/job');
          } catch (err) {
            alert(`Failed to delete job description: ${err.message}`);
          }
        }
      });
    });

  } catch (err) {
    if (loadingEl) loadingEl.style.display = 'none';
    listEl.innerHTML = `<p class="history-empty">Could not load history: ${err.message}</p>`;
  }
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str || '';
  return div.innerHTML;
}

function escapeAttr(str) {
  return (str || '').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
