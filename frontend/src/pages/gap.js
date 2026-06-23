/* =============================================
   CareerCraft AI — Gap Analysis Page
   ============================================= */

import { analyzeGap, isLoggedIn } from '../api.js';
import { state } from '../state.js';
import { renderAuthGate } from './resume.js';

export function renderGapPage(container) {
  if (!isLoggedIn()) {
    container.innerHTML = renderAuthGate('Gap Analysis');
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
        <div class="page-step-badge">Step 3 of 3</div>
        <h1 class="text-headline page-title">
          <span class="page-title-icon">📊</span>
          Skill Gap Analysis
        </h1>
        <p class="text-body-lg page-subtitle">Match your resume against the job description to discover your strengths and skill gaps.</p>
      </div>

      ${!hasBoth ? renderMissingData(resumeId, jobId) : renderAnalysisUI(resumeId, jobId)}
    </div>
  `;

  if (hasBoth) {
    bindGapEvents(container);
  }
}

function renderMissingData(resumeId, jobId) {
  return `
    <div class="gap-prereq glass">
      <h3 class="text-title" style="margin-bottom: var(--space-6); text-align: center;">Prerequisites Required</h3>
      <div class="prereq-checklist">
        <div class="prereq-item ${resumeId ? 'prereq-done' : 'prereq-missing'}">
          <span class="prereq-icon">${resumeId ? '✅' : '❌'}</span>
          <div class="prereq-info">
            <span class="prereq-label">Resume Uploaded</span>
            <span class="prereq-detail">${resumeId ? 'Ready for analysis' : 'Not uploaded yet'}</span>
          </div>
          ${!resumeId ? '<a href="#/resume" class="btn btn-outline btn-sm">Upload →</a>' : ''}
        </div>
        <div class="prereq-item ${jobId ? 'prereq-done' : 'prereq-missing'}">
          <span class="prereq-icon">${jobId ? '✅' : '❌'}</span>
          <div class="prereq-info">
            <span class="prereq-label">Job Description Parsed</span>
            <span class="prereq-detail">${jobId ? 'Ready for analysis' : 'Not parsed yet'}</span>
          </div>
          ${!jobId ? '<a href="#/job" class="btn btn-outline btn-sm">Add Job →</a>' : ''}
        </div>
      </div>
    </div>
  `;
}

function renderAnalysisUI(resumeId, jobId) {
  const resumeData = state.get('resumeData');
  const jobData = state.get('jobData');

  return `
    <!-- Input Summary -->
    <div class="gap-inputs-row">
      <div class="gap-input-card glass">
        <div class="gap-input-icon">📄</div>
        <div class="gap-input-info">
          <span class="gap-input-label">Resume</span>
          <span class="gap-input-value">${resumeData?.name || 'Uploaded'}</span>
        </div>
      </div>

      <div class="gap-vs">
        <span class="gap-vs-badge">VS</span>
      </div>

      <div class="gap-input-card glass">
        <div class="gap-input-icon">💼</div>
        <div class="gap-input-info">
          <span class="gap-input-label">Job Description</span>
          <span class="gap-input-value">${jobData?.title || 'Parsed'} ${jobData?.company ? `@ ${jobData.company}` : ''}</span>
        </div>
      </div>
    </div>

    <!-- Analyze Button -->
    <div class="gap-action-center">
      <button class="btn btn-primary btn-lg" id="analyze-btn" style="min-width: 280px;">
        <span class="btn-icon">🤖</span> Analyze Skill Match
      </button>
      <div class="form-message" id="gap-msg"></div>
    </div>

    <!-- Results (hidden initially) -->
    <div id="gap-results" style="display:none;">
      <!-- Score Ring -->
      <div class="gap-score-section">
        <div class="gap-score-ring-wrap">
          <svg class="gap-score-ring" viewBox="0 0 140 140">
            <circle class="gap-score-ring-bg" cx="70" cy="70" r="60" />
            <circle class="gap-score-ring-fill" cx="70" cy="70" r="60" id="score-ring-fill" />
          </svg>
          <div class="gap-score-ring-value">
            <span class="gap-score-number" id="score-number">0</span>
            <span class="gap-score-percent">%</span>
          </div>
        </div>
        <div class="gap-score-meta">
          <h3 class="text-title" id="score-label">Match Score</h3>
          <div class="gap-score-badges" id="score-badges"></div>
        </div>
      </div>

      <!-- Score Cards Row -->
      <div class="gap-metrics-row" id="metrics-row"></div>

      <!-- Skills Breakdown -->
      <div class="gap-skills-section">
        <div class="gap-skills-col glass" id="matched-skills-card">
          <div class="gap-skills-header gap-skills-matched">
            <span class="gap-skills-icon">✅</span>
            <h4>Matched Skills</h4>
            <span class="gap-skills-count" id="matched-count">0</span>
          </div>
          <div class="gap-skills-list" id="matched-skills-list"></div>
        </div>

        <div class="gap-skills-col glass" id="missing-skills-card">
          <div class="gap-skills-header gap-skills-missing">
            <span class="gap-skills-icon">❌</span>
            <h4>Missing Skills</h4>
            <span class="gap-skills-count" id="missing-count">0</span>
          </div>
          <div class="gap-skills-list" id="missing-skills-list"></div>
        </div>
      </div>

      <!-- Next Actions -->
      <div class="gap-next-actions">
        <a href="#/cover-letter" class="btn btn-primary btn-lg">
          <span class="btn-icon">✍️</span> Generate Cover Letter
        </a>
        <a href="#/study-plan" class="btn btn-outline btn-lg">
          <span class="btn-icon">📚</span> Get Study Plan
        </a>
      </div>
    </div>
  `;
}

function bindGapEvents(container) {
  const btn = container.querySelector('#analyze-btn');
  const msg = container.querySelector('#gap-msg');
  const resultsDiv = container.querySelector('#gap-results');

  btn?.addEventListener('click', async () => {
    const resumeId = state.get('resumeId');
    const jobId = state.get('jobId');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Analyzing...';
    msg.style.display = 'none';

    try {
      const data = await analyzeGap(resumeId, jobId);

      // Save match ID
      if (data.id) {
        state.set('matchId', data.id);
      }

      // Render results
      renderGapResults(container, data);
      resultsDiv.style.display = 'block';
      resultsDiv.style.animation = 'slide-up 0.6s var(--ease-out) both';

      showMsg(msg, 'Analysis complete!', 'success');

    } catch (err) {
      showMsg(msg, `Analysis failed: ${err.message}`, 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span class="btn-icon">🤖</span> Analyze Skill Match';
    }
  });
}

function renderGapResults(container, data) {
  const matchScore = data.match_score || 0;
  const weightedScore = data.weighted_score || null;
  const matched = data.matched_skills || [];
  const missing = data.missing_skills || [];

  // Animate score ring
  const ringFill = container.querySelector('#score-ring-fill');
  const scoreNum = container.querySelector('#score-number');
  const scoreLabel = container.querySelector('#score-label');
  const badges = container.querySelector('#score-badges');

  // Ring animation — circumference = 2π × 60 = 376.99
  const circumference = 2 * Math.PI * 60;
  ringFill.style.strokeDasharray = `${circumference}`;
  ringFill.style.strokeDashoffset = `${circumference}`;

  // Determine color based on score
  let ringColor, labelText, badgeHTML;
  if (matchScore >= 80) {
    ringColor = 'var(--emerald-400)';
    labelText = 'Excellent Match!';
    badgeHTML = '<span class="gap-badge gap-badge-excellent">⭐ Excellent</span>';
  } else if (matchScore >= 60) {
    ringColor = 'var(--primary-400)';
    labelText = 'Good Match';
    badgeHTML = '<span class="gap-badge gap-badge-good">👍 Good</span>';
  } else if (matchScore >= 40) {
    ringColor = 'var(--amber-400)';
    labelText = 'Moderate Match';
    badgeHTML = '<span class="gap-badge gap-badge-moderate">📝 Moderate</span>';
  } else {
    ringColor = 'var(--rose-400)';
    labelText = 'Needs Work';
    badgeHTML = '<span class="gap-badge gap-badge-low">⚠️ Low</span>';
  }

  ringFill.style.stroke = ringColor;

  // Animate score number
  animateNumber(scoreNum, matchScore, 1500);

  // Animate ring fill
  setTimeout(() => {
    const offset = circumference - (matchScore / 100) * circumference;
    ringFill.style.transition = 'stroke-dashoffset 1.5s cubic-bezier(0.16, 1, 0.3, 1)';
    ringFill.style.strokeDashoffset = offset;
  }, 100);

  scoreLabel.textContent = labelText;
  badges.innerHTML = badgeHTML;

  // Metrics row
  const metricsRow = container.querySelector('#metrics-row');
  metricsRow.innerHTML = `
    <div class="gap-metric glass">
      <div class="gap-metric-value" style="color: ${ringColor};">${matchScore}%</div>
      <div class="gap-metric-label">Match Score</div>
    </div>
    ${weightedScore !== null ? `
    <div class="gap-metric glass">
      <div class="gap-metric-value" style="color: var(--violet-400);">${weightedScore}%</div>
      <div class="gap-metric-label">Weighted Score</div>
    </div>
    ` : ''}
    <div class="gap-metric glass">
      <div class="gap-metric-value" style="color: var(--emerald-400);">${matched.length}</div>
      <div class="gap-metric-label">Skills Matched</div>
    </div>
    <div class="gap-metric glass">
      <div class="gap-metric-value" style="color: var(--rose-400);">${missing.length}</div>
      <div class="gap-metric-label">Skills Missing</div>
    </div>
  `;

  // Matched skills
  const matchedList = container.querySelector('#matched-skills-list');
  const matchedCount = container.querySelector('#matched-count');
  matchedCount.textContent = matched.length;
  matchedList.innerHTML = matched.length
    ? matched.map((s, i) => `<span class="skill-tag skill-tag-matched" style="animation-delay: ${i * 0.04}s">${s}</span>`).join('')
    : '<p class="text-caption">No matched skills found.</p>';

  // Missing skills
  const missingList = container.querySelector('#missing-skills-list');
  const missingCount = container.querySelector('#missing-count');
  missingCount.textContent = missing.length;
  missingList.innerHTML = missing.length
    ? missing.map((s, i) => `<span class="skill-tag skill-tag-missing" style="animation-delay: ${i * 0.04}s">${s}</span>`).join('')
    : '<p class="text-caption">No gaps — you match all requirements!</p>';
}

function animateNumber(el, target, duration) {
  const start = performance.now();
  function update(now) {
    const elapsed = now - start;
    const progress = Math.min(elapsed / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(eased * target);
    if (progress < 1) requestAnimationFrame(update);
  }
  requestAnimationFrame(update);
}

function showMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = `form-message ${type}`;
  el.style.display = 'block';
  if (type === 'success') setTimeout(() => { el.style.display = 'none'; }, 4000);
}
