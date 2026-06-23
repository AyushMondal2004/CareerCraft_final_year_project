/* =============================================
   CareerCraft AI — Study Planner Page
   ============================================= */

import { generateStudyPlan, recommendSkill, isLoggedIn } from '../api.js';
import { state } from '../state.js';
import { renderAuthGate } from './resume.js';

export function renderStudyPlanPage(container) {
  if (!isLoggedIn()) {
    container.innerHTML = renderAuthGate('Study Planner');
    return;
  }

  const matchId = state.get('matchId');

  container.innerHTML = `
    <div class="page-bg">
      <div class="page-bg-orb page-bg-orb-1"></div>
      <div class="page-bg-orb page-bg-orb-2"></div>
    </div>

    <div class="page-container">
      <div class="page-header">
        <h1 class="text-headline page-title">
          <span class="page-title-icon">📚</span>
          Study Planner
        </h1>
        <p class="text-body-lg page-subtitle">Get a curated learning roadmap with resources for every skill gap — powered by AI.</p>
      </div>

      <div class="sp-layout">
        <!-- Mode Selector -->
        <div class="sp-modes glass">
          <div class="sp-mode-tabs">
            <button class="sp-mode-tab active" data-mode="plan" id="mode-plan-btn">
              <span class="sp-mode-tab-icon">🗺️</span>
              <span class="sp-mode-tab-label">Full Plan</span>
              <span class="sp-mode-tab-desc">From gap analysis</span>
            </button>
            <button class="sp-mode-tab" data-mode="single" id="mode-single-btn">
              <span class="sp-mode-tab-icon">🔍</span>
              <span class="sp-mode-tab-label">Single Skill</span>
              <span class="sp-mode-tab-desc">Search any skill</span>
            </button>
          </div>
        </div>

        <!-- Full Plan Mode -->
        <div class="sp-mode-content" id="mode-plan" style="display:block;">
          ${matchId ? renderPlanMode(matchId) : renderNoMatchId()}
        </div>

        <!-- Single Skill Mode -->
        <div class="sp-mode-content" id="mode-single" style="display:none;">
          <div class="sp-single-card glass">
            <div class="form-group">
              <label class="form-label" for="sp-skill-input">Skill to Learn</label>
              <div class="input-wrap">
                <span class="input-icon">🎯</span>
                <input type="text" id="sp-skill-input" class="form-input" placeholder="e.g. Docker, React, Kubernetes..." />
              </div>
            </div>
            <button class="btn btn-primary btn-lg btn-full" id="sp-single-btn">
              <span class="btn-icon">🔍</span> Find Resources
            </button>
            <div class="form-message" id="sp-single-msg"></div>
          </div>

          <div id="sp-single-results"></div>
        </div>

        <!-- Plan Results -->
        <div id="sp-plan-results"></div>
      </div>
    </div>
  `;

  bindStudyPlanEvents(container);
}

function renderPlanMode(matchId) {
  return `
    <div class="sp-plan-trigger glass">
      <div class="sp-plan-trigger-info">
        <div class="sp-plan-trigger-icon">🧩</div>
        <div>
          <h4 class="sp-plan-trigger-title">Generate from Gap Analysis</h4>
          <p class="sp-plan-trigger-desc">Creates a roadmap for your top 5 missing skills with curated resources.</p>
          <span class="sp-plan-trigger-id">Match ID: ${matchId.slice(0, 16)}...</span>
        </div>
      </div>
      <button class="btn btn-primary btn-lg" id="sp-plan-btn">
        <span class="btn-icon">🚀</span> Generate Study Plan
      </button>
      <div class="form-message" id="sp-plan-msg"></div>
    </div>
  `;
}

function renderNoMatchId() {
  return `
    <div class="sp-plan-trigger glass" style="text-align: center;">
      <div class="sp-plan-trigger-icon" style="font-size: 2.5rem; margin-bottom: var(--space-4);">📊</div>
      <h4 class="sp-plan-trigger-title">No Gap Analysis Found</h4>
      <p class="sp-plan-trigger-desc">Run a Gap Analysis first to generate a full study plan, or use the Single Skill tab to search any skill.</p>
      <a href="#/gap" class="btn btn-outline btn-lg" style="margin-top: var(--space-4);">
        <span class="btn-icon">📊</span> Go to Gap Analysis
      </a>
    </div>
  `;
}

function renderSkillSection(skillData, index) {
  const { skill, materials } = skillData;
  const typeIcons = {
    'Documentation': '📖',
    'Video': '🎬',
    'Course': '🎓',
    'Article': '📝',
    'Practice': '💻',
  };
  const difficultyColors = {
    'beginner': 'sp-diff-beginner',
    'intermediate': 'sp-diff-intermediate',
    'advanced': 'sp-diff-advanced',
  };

  return `
    <div class="sp-skill-section glass" style="animation-delay: ${index * 0.1}s">
      <div class="sp-skill-header">
        <div class="sp-skill-number">${index + 1}</div>
        <div class="sp-skill-info">
          <h3 class="sp-skill-name">${escapeHtml(skill)}</h3>
          <span class="sp-skill-count">${materials.length} resources</span>
        </div>
      </div>

      <div class="sp-resources-grid">
        ${materials.map(r => `
          <a href="${escapeHtml(r.url)}" target="_blank" rel="noopener noreferrer" class="sp-resource-card">
            <div class="sp-resource-top">
              <span class="sp-resource-type-icon">${typeIcons[r.type] || '📄'}</span>
              <span class="sp-resource-type">${escapeHtml(r.type)}</span>
              <span class="sp-resource-diff ${difficultyColors[r.difficulty] || ''}">${escapeHtml(r.difficulty)}</span>
            </div>
            <h4 class="sp-resource-title">${escapeHtml(r.title)}</h4>
            <div class="sp-resource-bottom">
              <span class="sp-resource-source">${escapeHtml(r.source)}</span>
              <span class="sp-resource-link">Open ↗</span>
            </div>
          </a>
        `).join('')}
      </div>
    </div>
  `;
}

function bindStudyPlanEvents(container) {
  const planBtn = container.querySelector('#sp-plan-btn');
  const singleBtn = container.querySelector('#sp-single-btn');
  const planResults = container.querySelector('#sp-plan-results');
  const singleResults = container.querySelector('#sp-single-results');

  // Mode tabs
  const modePlan = container.querySelector('#mode-plan');
  const modeSingle = container.querySelector('#mode-single');
  const modePlanBtn = container.querySelector('#mode-plan-btn');
  const modeSingleBtn = container.querySelector('#mode-single-btn');

  modePlanBtn?.addEventListener('click', () => {
    modePlan.style.display = 'block';
    modeSingle.style.display = 'none';
    modePlanBtn.classList.add('active');
    modeSingleBtn.classList.remove('active');
  });

  modeSingleBtn?.addEventListener('click', () => {
    modePlan.style.display = 'none';
    modeSingle.style.display = 'block';
    modeSingleBtn.classList.add('active');
    modePlanBtn.classList.remove('active');
  });

  // Full plan generation
  planBtn?.addEventListener('click', async () => {
    const msg = container.querySelector('#sp-plan-msg');
    const matchId = state.get('matchId');

    planBtn.disabled = true;
    planBtn.innerHTML = '<span class="spinner"></span> Generating plan (may take a moment)...';
    msg.style.display = 'none';

    try {
      const data = await generateStudyPlan(matchId);

      if (!data || !data.length) {
        showMsg(msg, 'No missing skills found — you match all requirements!', 'success');
        planResults.innerHTML = `
          <div class="sp-empty glass" style="text-align: center; padding: var(--space-10);">
            <span style="font-size: 3rem;">🎉</span>
            <h3 class="text-title" style="margin-top: var(--space-4);">No Gaps Found!</h3>
            <p class="text-caption">You already have all the required skills. Great job!</p>
          </div>
        `;
        return;
      }

      // Render skill sections
      planResults.innerHTML = `
        <div class="sp-plan-summary glass">
          <div class="sp-plan-summary-icon">🗺️</div>
          <div>
            <h3 class="text-title">Your Learning Roadmap</h3>
            <p class="text-caption">${data.length} skills · ${data.reduce((t, s) => t + s.materials.length, 0)} resources curated by AI</p>
          </div>
        </div>
        ${data.map((s, i) => renderSkillSection(s, i)).join('')}
      `;

      showMsg(msg, 'Study plan generated!', 'success');

    } catch (err) {
      showMsg(msg, `Failed: ${err.message}`, 'error');
    } finally {
      planBtn.disabled = false;
      planBtn.innerHTML = '<span class="btn-icon">🚀</span> Generate Study Plan';
    }
  });

  // Single skill search
  singleBtn?.addEventListener('click', async () => {
    const input = container.querySelector('#sp-skill-input');
    const msg = container.querySelector('#sp-single-msg');
    const skill = input?.value.trim();

    if (!skill) return showMsg(msg, 'Enter a skill name', 'error');

    singleBtn.disabled = true;
    singleBtn.innerHTML = '<span class="spinner"></span> Searching...';

    try {
      const data = await recommendSkill(skill);

      singleResults.innerHTML = renderSkillSection(
        { skill: data.skill || skill, materials: data.materials || [] },
        0
      );
      singleResults.querySelector('.sp-skill-section').style.animation = 'slide-up 0.5s var(--ease-out) both';

      showMsg(msg, `Found ${(data.materials || []).length} resources!`, 'success');
    } catch (err) {
      showMsg(msg, `Failed: ${err.message}`, 'error');
    } finally {
      singleBtn.disabled = false;
      singleBtn.innerHTML = '<span class="btn-icon">🔍</span> Find Resources';
    }
  });

  // Enter key for single skill
  container.querySelector('#sp-skill-input')?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      singleBtn?.click();
    }
  });
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str || '';
  return div.innerHTML;
}

function showMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = `form-message ${type}`;
  el.style.display = 'block';
  if (type === 'success') setTimeout(() => { el.style.display = 'none'; }, 5000);
}
