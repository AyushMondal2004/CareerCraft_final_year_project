/* =============================================
   CareerCraft AI — Resume Upload Page
   ============================================= */

import { uploadResume, listResumes, deleteResume, isLoggedIn } from '../api.js';
import { state } from '../state.js';
import { navigateTo } from '../router.js';

export function renderResumePage(container) {
  if (!isLoggedIn()) {
    container.innerHTML = renderAuthGate('Resume Upload');
    return;
  }

  const existingResume = state.get('resumeData');
  const existingId = state.get('resumeId');

  container.innerHTML = `
    <div class="page-bg">
      <div class="page-bg-orb page-bg-orb-1"></div>
      <div class="page-bg-orb page-bg-orb-2"></div>
    </div>

    <div class="page-container">
      <div class="page-header">
        <div class="page-step-badge">Step 1 of 3</div>
        <h1 class="text-headline page-title">
          <span class="page-title-icon">📄</span>
          Upload Your Resume
        </h1>
        <p class="text-body-lg page-subtitle">Upload your PDF resume and our NLP engine will extract your skills, experience, and profile data.</p>
      </div>

      <div class="page-content-grid">
        <!-- Upload Card -->
        <div class="upload-card glass" id="upload-card">
          <div class="upload-zone" id="upload-zone">
            <div class="upload-zone-icon" id="upload-zone-icon">📁</div>
            <h3 class="upload-zone-title" id="upload-zone-title">Drop your PDF here</h3>
            <p class="upload-zone-subtitle" id="upload-zone-subtitle">or click to browse files</p>
            <input type="file" id="file-input" accept=".pdf" hidden />
            <div class="upload-zone-badge">PDF only · Max 10MB</div>
          </div>

          <div class="upload-file-info" id="file-info" style="display:none;">
            <div class="file-info-icon">📄</div>
            <div class="file-info-details">
              <div class="file-info-name" id="file-name"></div>
              <div class="file-info-size" id="file-size"></div>
            </div>
            <button class="file-info-remove" id="file-remove" title="Remove file">✕</button>
          </div>

          <button class="btn btn-primary btn-lg btn-full" id="upload-btn" disabled>
            <span class="btn-icon">🚀</span> Upload & Parse Resume
          </button>

          <div class="form-message" id="upload-msg"></div>

          <!-- Progress bar -->
          <div class="upload-progress" id="upload-progress" style="display:none;">
            <div class="upload-progress-bar" id="upload-progress-bar"></div>
            <div class="upload-progress-text" id="upload-progress-text">Parsing resume...</div>
          </div>
        </div>

        <!-- Results Card -->
        <div class="result-card glass" id="result-card" style="display:${existingResume ? 'block' : 'none'};">
          <div class="result-header">
            <div class="result-icon-success">✅</div>
            <h3 class="text-title">Resume Parsed Successfully</h3>
          </div>

          <div class="result-body" id="result-body">
            ${existingResume ? renderResults(existingResume, existingId) : ''}
          </div>

          <div class="result-actions">
            <a href="#/job" class="btn btn-primary btn-lg btn-full">
              <span class="btn-icon">💼</span> Next: Add Job Description →
            </a>
          </div>
        </div>

        <!-- Previous Resumes -->
        <div class="history-section" id="resume-history">
          <div class="history-header">
            <h3 class="history-title">📂 Previous Uploads</h3>
            <span class="history-loading" id="history-loading">Loading...</span>
          </div>
          <div class="history-list" id="resume-history-list"></div>
        </div>
      </div>
    </div>
  `;

  bindResumeEvents(container);
  loadResumeHistory(container);
}

function renderResults(data, id) {
  const name = data.name || 'Unknown';
  const skills = data.skills || [];

  return `
    <div class="result-field">
      <span class="result-field-label">Name Detected</span>
      <span class="result-field-value">${name}</span>
    </div>
    <div class="result-field result-field-full">
      <span class="result-field-label">Skills Found (${skills.length})</span>
      <div class="result-skills">
        ${skills.map(s => `<span class="skill-tag">${s}</span>`).join('')}
      </div>
    </div>
  `;
}

function renderAuthGate(pageName) {
  return `
    <div class="page-bg">
      <div class="page-bg-orb page-bg-orb-1"></div>
      <div class="page-bg-orb page-bg-orb-2"></div>
    </div>
    <div class="page-container">
      <div class="auth-gate glass">
        <div class="auth-gate-icon">🔒</div>
        <h2 class="text-title">Login Required</h2>
        <p class="text-caption">Please login to access ${pageName}.</p>
        <a href="#/login" class="btn btn-primary btn-lg">
          <span class="btn-icon">→</span> Go to Login
        </a>
      </div>
    </div>
  `;
}

function bindResumeEvents(container) {
  const zone = container.querySelector('#upload-zone');
  const fileInput = container.querySelector('#file-input');
  const fileInfo = container.querySelector('#file-info');
  const fileName = container.querySelector('#file-name');
  const fileSize = container.querySelector('#file-size');
  const fileRemove = container.querySelector('#file-remove');
  const uploadBtn = container.querySelector('#upload-btn');
  const uploadMsg = container.querySelector('#upload-msg');
  const progressWrap = container.querySelector('#upload-progress');
  const progressBar = container.querySelector('#upload-progress-bar');
  const progressText = container.querySelector('#upload-progress-text');
  const resultCard = container.querySelector('#result-card');
  const resultBody = container.querySelector('#result-body');
  const zoneIcon = container.querySelector('#upload-zone-icon');
  const zoneTitle = container.querySelector('#upload-zone-title');
  const zoneSub = container.querySelector('#upload-zone-subtitle');

  let selectedFile = null;

  // Click to browse
  zone.addEventListener('click', () => fileInput.click());

  // File selected
  fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) selectFile(file);
  });

  // Drag & Drop
  zone.addEventListener('dragover', (e) => {
    e.preventDefault();
    zone.classList.add('dragover');
  });

  zone.addEventListener('dragleave', () => {
    zone.classList.remove('dragover');
  });

  zone.addEventListener('drop', (e) => {
    e.preventDefault();
    zone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file && file.type === 'application/pdf') {
      selectFile(file);
    } else {
      showMsg(uploadMsg, 'Only PDF files are accepted', 'error');
    }
  });

  function selectFile(file) {
    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);
    fileInfo.style.display = 'flex';
    zoneIcon.textContent = '✅';
    zoneTitle.textContent = 'File selected!';
    zoneSub.textContent = 'Click upload to parse';
    uploadBtn.disabled = false;
  }

  // Remove file
  fileRemove.addEventListener('click', (e) => {
    e.stopPropagation();
    selectedFile = null;
    fileInput.value = '';
    fileInfo.style.display = 'none';
    zoneIcon.textContent = '📁';
    zoneTitle.textContent = 'Drop your PDF here';
    zoneSub.textContent = 'or click to browse files';
    uploadBtn.disabled = true;
  });

  // Upload
  uploadBtn.addEventListener('click', async () => {
    if (!selectedFile) return;

    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<span class="spinner"></span> Parsing...';
    progressWrap.style.display = 'block';
    uploadMsg.style.display = 'none';

    // Fake progress animation
    let progress = 0;
    const interval = setInterval(() => {
      progress = Math.min(progress + Math.random() * 15, 90);
      progressBar.style.width = `${progress}%`;
    }, 300);

    try {
      const data = await uploadResume(selectedFile);

      clearInterval(interval);
      progressBar.style.width = '100%';
      progressText.textContent = 'Complete!';

      // Save state
      const resumeData = {
        name: data.parsed_profile?.name || 'Unknown',
        skills: data.parsed_profile?.skills || [],
      };
      state.set('resumeId', data.id);
      state.set('resumeData', resumeData);

      // Show results
      setTimeout(() => {
        resultBody.innerHTML = renderResults(resumeData, data.id);
        resultCard.style.display = 'block';
        resultCard.style.animation = 'slide-up 0.5s var(--ease-out) both';
        progressWrap.style.display = 'none';
        showMsg(uploadMsg, 'Resume parsed successfully!', 'success');
      }, 500);

    } catch (err) {
      clearInterval(interval);
      progressWrap.style.display = 'none';
      showMsg(uploadMsg, `Upload failed: ${err.message}`, 'error');
    } finally {
      uploadBtn.disabled = false;
      uploadBtn.innerHTML = '<span class="btn-icon">🚀</span> Upload & Parse Resume';
    }
  });
}

function formatFileSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1048576).toFixed(1) + ' MB';
}

function showMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = `form-message ${type}`;
  el.style.display = 'block';
}

async function loadResumeHistory(container) {
  const listEl = container.querySelector('#resume-history-list');
  const loadingEl = container.querySelector('#history-loading');

  try {
    const resumes = await listResumes();
    if (loadingEl) loadingEl.style.display = 'none';

    if (!resumes || resumes.length === 0) {
      listEl.innerHTML = '<p class="history-empty">No previous resumes found. Upload your first one above!</p>';
      return;
    }

    listEl.innerHTML = resumes.map(r => {
      const date = r.created_at ? new Date(r.created_at).toLocaleDateString('en-US', {
        month: 'short', day: 'numeric', year: 'numeric',
      }) : '';
      const skillCount = (r.skills || []).length;
      const isActive = state.get('resumeId') === r.id;

      return `
        <div class="history-card ${isActive ? 'history-card-active' : ''}" data-id="${r.id}" data-name="${escapeAttr(r.name)}" data-skills='${JSON.stringify(r.skills || [])}'>
          <div class="history-card-icon">📄</div>
          <div class="history-card-info">
            <span class="history-card-title">${escapeHtml(r.filename)}</span>
            <span class="history-card-meta">
              ${r.name ? escapeHtml(r.name) + ' · ' : ''}${skillCount} skills${date ? ' · ' + date : ''}
            </span>
          </div>
          <div class="history-card-actions">
            ${isActive ? '<span class="history-active-badge">Active</span>' : '<button class="btn btn-outline btn-sm history-use-btn">Use</button>'}
            <button class="btn btn-outline btn-sm history-delete-btn" title="Delete Resume">🗑️</button>
          </div>
        </div>
      `;
    }).join('');

    // Bind click handlers for Use
    listEl.querySelectorAll('.history-use-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        const card = e.target.closest('.history-card');
        const id = card.dataset.id;
        const name = card.dataset.name;
        let skills = [];
        try { skills = JSON.parse(card.dataset.skills); } catch {}

        state.set('resumeId', id);
        state.set('resumeData', { name, skills });

        // Re-render by navigating to the same page
        navigateTo('/resume');
      });
    });

    // Bind click handlers for Delete
    listEl.querySelectorAll('.history-delete-btn').forEach(btn => {
      btn.addEventListener('click', async (e) => {
        e.stopPropagation();
        const card = e.target.closest('.history-card');
        const id = card.dataset.id;
        const filename = card.querySelector('.history-card-title').textContent;

        if (confirm(`Are you sure you want to delete the resume "${filename}"?`)) {
          try {
            await deleteResume(id);
            if (state.get('resumeId') === id) {
              state.set('resumeId', null);
              state.set('resumeData', null);
            }
            navigateTo('/resume');
          } catch (err) {
            alert(`Failed to delete resume: ${err.message}`);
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

export { renderAuthGate };
