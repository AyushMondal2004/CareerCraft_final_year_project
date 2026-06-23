/* =============================================
   CareerCraft AI — Cover Letter Page
   ============================================= */

import { generateCoverLetter, isLoggedIn } from '../api.js';
import { state } from '../state.js';
import { renderAuthGate } from './resume.js';

export function renderCoverLetterPage(container) {
  if (!isLoggedIn()) {
    container.innerHTML = renderAuthGate('Cover Letter');
    return;
  }

  const resumeId = state.get('resumeId');
  const jobId = state.get('jobId');
  const hasBoth = resumeId && jobId;

  container.innerHTML = `
    <div class="page-bg">
      <div class="page-bg-orb page-bg-orb-1"></div>
      <div class="page-bg-orb page-bg-orb-2"></div>
    </div>

    <div class="page-container">
      <div class="page-header">
        <h1 class="text-headline page-title">
          <span class="page-title-icon">✍️</span>
          AI Cover Letter
        </h1>
        <p class="text-body-lg page-subtitle">Generate a tailored cover letter powered by Groq + Llama 3, perfectly matched to the job description.</p>
      </div>

      ${!hasBoth ? renderPrereqs(resumeId, jobId) : renderCoverLetterUI()}
    </div>
  `;

  if (hasBoth) {
    bindCoverLetterEvents(container);
  }
}

function renderPrereqs(resumeId, jobId) {
  return `
    <div class="gap-prereq glass">
      <h3 class="text-title" style="margin-bottom: var(--space-6); text-align: center;">Prerequisites Required</h3>
      <div class="prereq-checklist">
        <div class="prereq-item ${resumeId ? 'prereq-done' : 'prereq-missing'}">
          <span class="prereq-icon">${resumeId ? '✅' : '❌'}</span>
          <div class="prereq-info">
            <span class="prereq-label">Resume Uploaded</span>
            <span class="prereq-detail">${resumeId ? `ID: ${resumeId.slice(0, 12)}...` : 'Not uploaded yet'}</span>
          </div>
          ${!resumeId ? '<a href="#/resume" class="btn btn-outline btn-sm">Upload →</a>' : ''}
        </div>
        <div class="prereq-item ${jobId ? 'prereq-done' : 'prereq-missing'}">
          <span class="prereq-icon">${jobId ? '✅' : '❌'}</span>
          <div class="prereq-info">
            <span class="prereq-label">Job Description Parsed</span>
            <span class="prereq-detail">${jobId ? `ID: ${jobId.slice(0, 12)}...` : 'Not parsed yet'}</span>
          </div>
          ${!jobId ? '<a href="#/job" class="btn btn-outline btn-sm">Add Job →</a>' : ''}
        </div>
      </div>
    </div>
  `;
}

function renderCoverLetterUI() {
  const jobData = state.get('jobData');
  const resumeData = state.get('resumeData');

  return `
    <div class="page-content-grid" style="max-width: 780px;">
      <!-- Tone Selector -->
      <div class="cl-config-card glass">
        <h3 class="text-title" style="margin-bottom: var(--space-6);">Configure Your Letter</h3>

        <div class="cl-context-row">
          <div class="cl-context-item">
            <span class="cl-context-icon">📄</span>
            <span class="cl-context-text">${resumeData?.name || 'Your Resume'}</span>
          </div>
          <span class="cl-context-arrow">→</span>
          <div class="cl-context-item">
            <span class="cl-context-icon">💼</span>
            <span class="cl-context-text">${jobData?.title || 'Target Job'}${jobData?.company ? ` @ ${jobData.company}` : ''}</span>
          </div>
        </div>

        <div class="form-group" style="margin-top: var(--space-6);">
          <label class="form-label">Select Tone</label>
          <div class="cl-tone-selector">
            <label class="cl-tone-option">
              <input type="radio" name="tone" value="professional" checked />
              <div class="cl-tone-card glass">
                <span class="cl-tone-icon">👔</span>
                <span class="cl-tone-name">Professional</span>
                <span class="cl-tone-desc">Formal and polished</span>
              </div>
            </label>
            <label class="cl-tone-option">
              <input type="radio" name="tone" value="enthusiastic" />
              <div class="cl-tone-card glass">
                <span class="cl-tone-icon">🔥</span>
                <span class="cl-tone-name">Enthusiastic</span>
                <span class="cl-tone-desc">Energetic and passionate</span>
              </div>
            </label>
            <label class="cl-tone-option">
              <input type="radio" name="tone" value="confident" />
              <div class="cl-tone-card glass">
                <span class="cl-tone-icon">💪</span>
                <span class="cl-tone-name">Confident</span>
                <span class="cl-tone-desc">Bold and assertive</span>
              </div>
            </label>
          </div>
        </div>

        <button class="btn btn-primary btn-lg btn-full" id="generate-btn" style="margin-top: var(--space-4);">
          <span class="btn-icon">✨</span> Generate Cover Letter
        </button>
        <div class="form-message" id="cl-msg"></div>
      </div>

      <!-- Result -->
      <div class="cl-result-card glass" id="cl-result" style="display:none;">
        <div class="cl-result-header">
          <div class="cl-result-header-left">
            <span class="cl-result-icon">✅</span>
            <h3 class="text-title">Your Cover Letter</h3>
          </div>
          <div class="cl-result-actions-top">
            <button class="btn btn-outline btn-sm" id="copy-btn" title="Copy to clipboard">
              <span class="btn-icon">📋</span> Copy
            </button>
          </div>
        </div>

        <div class="cl-letter-wrap" id="cl-letter-wrap">
          <div class="cl-letter-content" id="cl-letter-content"></div>
        </div>

        <div class="cl-result-footer">
          <div class="cl-tone-badge" id="cl-tone-badge"></div>
          <div class="cl-word-count" id="cl-word-count"></div>
        </div>
      </div>
    </div>
  `;
}

function bindCoverLetterEvents(container) {
  const btn = container.querySelector('#generate-btn');
  const msg = container.querySelector('#cl-msg');
  const resultCard = container.querySelector('#cl-result');
  const letterContent = container.querySelector('#cl-letter-content');
  const toneBadge = container.querySelector('#cl-tone-badge');
  const wordCount = container.querySelector('#cl-word-count');
  const copyBtn = container.querySelector('#copy-btn');

  // Generate
  btn?.addEventListener('click', async () => {
    const tone = container.querySelector('input[name="tone"]:checked')?.value || 'professional';
    const resumeId = state.get('resumeId');
    const jobId = state.get('jobId');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Groq is writing...';
    msg.style.display = 'none';

    try {
      const data = await generateCoverLetter(resumeId, jobId, tone);
      const letter = data.cover_letter || data;

      // Render letter with paragraph formatting
      const formatted = formatLetter(letter);
      letterContent.innerHTML = formatted;

      // Tone badge
      const toneIcons = { professional: '👔', enthusiastic: '🔥', confident: '💪' };
      toneBadge.innerHTML = `<span>${toneIcons[tone] || '✍️'}</span> ${tone.charAt(0).toUpperCase() + tone.slice(1)} Tone`;

      // Word count
      const words = letter.trim().split(/\s+/).length;
      wordCount.textContent = `${words} words`;

      // Show result
      resultCard.style.display = 'block';
      resultCard.style.animation = 'slide-up 0.5s var(--ease-out) both';

      // Store for potential reuse
      state.set('coverLetterText', letter);
      state.set('coverLetterTone', tone);

      showMsg(msg, 'Cover letter generated!', 'success');

    } catch (err) {
      showMsg(msg, `Generation failed: ${err.message}`, 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span class="btn-icon">✨</span> Generate Cover Letter';
    }
  });

  // Copy
  copyBtn?.addEventListener('click', async () => {
    const letter = state.get('coverLetterText');
    if (!letter) return;

    try {
      await navigator.clipboard.writeText(letter);
      copyBtn.innerHTML = '<span class="btn-icon">✅</span> Copied!';
      setTimeout(() => {
        copyBtn.innerHTML = '<span class="btn-icon">📋</span> Copy';
      }, 2000);
    } catch {
      // Fallback
      const ta = document.createElement('textarea');
      ta.value = letter;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      copyBtn.innerHTML = '<span class="btn-icon">✅</span> Copied!';
      setTimeout(() => {
        copyBtn.innerHTML = '<span class="btn-icon">📋</span> Copy';
      }, 2000);
    }
  });
}

function formatLetter(text) {
  // Convert newlines to paragraphs
  return text
    .split(/\n\n+/)
    .map(p => p.trim())
    .filter(Boolean)
    .map(p => `<p>${p.replace(/\n/g, '<br />')}</p>`)
    .join('');
}

function showMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = `form-message ${type}`;
  el.style.display = 'block';
  if (type === 'success') setTimeout(() => { el.style.display = 'none'; }, 4000);
}
