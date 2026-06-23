/* =============================================
   CareerCraft AI — Login / Signup / Reset Page
   ============================================= */

import { login, signup, forgotPassword, resetPassword, isLoggedIn, clearToken } from '../api.js';
import { state } from '../state.js';
import { navigateTo } from '../router.js';

export function renderLoginPage(container) {
  // If already logged in, show dashboard-like state
  const loggedIn = isLoggedIn();

  container.innerHTML = `
    <div class="page-bg">
      <div class="page-bg-orb page-bg-orb-1"></div>
      <div class="page-bg-orb page-bg-orb-2"></div>
    </div>

    <div class="page-container auth-page">
      ${loggedIn ? renderLoggedInState() : renderAuthTabs()}
    </div>
  `;

  if (loggedIn) {
    bindLoggedInEvents(container);
  } else {
    bindAuthEvents(container);
  }
}

function renderLoggedInState() {
  return `
    <div class="auth-card glass">
      <div class="auth-card-header">
        <div class="auth-icon-wrap auth-icon-success">
          <span>✅</span>
        </div>
        <h1 class="text-title">You're Logged In</h1>
        <p class="text-caption">Your session is active. Start preparing your career!</p>
      </div>

      <div class="auth-session-info">
        <div class="session-id-row">
          <span class="session-label">Resume ID</span>
          <span class="session-value">${state.get('resumeId') || '—'}</span>
        </div>
        <div class="session-id-row">
          <span class="session-label">Job ID</span>
          <span class="session-value">${state.get('jobId') || '—'}</span>
        </div>
        <div class="session-id-row">
          <span class="session-label">Match ID</span>
          <span class="session-value">${state.get('matchId') || '—'}</span>
        </div>
      </div>

      <div class="auth-actions-stack">
        <a href="#/resume" class="btn btn-primary btn-lg btn-full">
          <span class="btn-icon">📄</span> Go to Resume Upload
        </a>
        <button class="btn btn-outline btn-lg btn-full" id="logout-btn">
          <span class="btn-icon">🚪</span> Logout
        </button>
      </div>
    </div>
  `;
}

function renderAuthTabs() {
  return `
    <div class="auth-card glass">
      <div class="auth-card-header">
        <div class="auth-icon-wrap">
          <span>🔐</span>
        </div>
        <h1 class="text-title">Welcome to CareerCraft</h1>
        <p class="text-caption">Sign in to access your AI career tools</p>
      </div>

      <div class="auth-tabs">
        <button class="auth-tab active" data-tab="login">Login</button>
        <button class="auth-tab" data-tab="signup">Sign Up</button>
        <button class="auth-tab" data-tab="reset">Reset</button>
        <div class="auth-tab-indicator"></div>
      </div>

      <!-- LOGIN TAB -->
      <div class="auth-tab-content active" id="tab-login">
        <form id="login-form" class="auth-form" autocomplete="on">
          <div class="form-group">
            <label class="form-label" for="login-email">Email Address</label>
            <div class="input-wrap">
              <span class="input-icon">📧</span>
              <input type="email" id="login-email" class="form-input" placeholder="you@example.com" required autocomplete="email" />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="login-password">Password</label>
            <div class="input-wrap">
              <span class="input-icon">🔑</span>
              <input type="password" id="login-password" class="form-input" placeholder="Enter password" required autocomplete="current-password" />
            </div>
          </div>
          <button type="submit" class="btn btn-primary btn-lg btn-full" id="login-submit">
            <span class="btn-icon">→</span> Sign In
          </button>
          <div class="form-message" id="login-msg"></div>
        </form>
      </div>

      <!-- SIGNUP TAB -->
      <div class="auth-tab-content" id="tab-signup">
        <form id="signup-form" class="auth-form">
          <div class="form-group">
            <label class="form-label" for="signup-name">Full Name</label>
            <div class="input-wrap">
              <span class="input-icon">👤</span>
              <input type="text" id="signup-name" class="form-input" placeholder="John Doe" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="signup-email">Email Address</label>
            <div class="input-wrap">
              <span class="input-icon">📧</span>
              <input type="email" id="signup-email" class="form-input" placeholder="you@example.com" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="signup-password">Password</label>
            <div class="input-wrap">
              <span class="input-icon">🔑</span>
              <input type="password" id="signup-password" class="form-input" placeholder="Create a strong password" required />
            </div>
          </div>
          <button type="submit" class="btn btn-primary btn-lg btn-full" id="signup-submit">
            <span class="btn-icon">✨</span> Create Account
          </button>
          <div class="form-message" id="signup-msg"></div>
        </form>
      </div>

      <!-- RESET TAB -->
      <div class="auth-tab-content" id="tab-reset">
        <div class="auth-form">
          <p class="text-caption" style="margin-bottom: var(--space-5);">Since there's no email server, the reset token will appear in your <strong>backend terminal</strong>.</p>

          <div class="form-group">
            <label class="form-label" for="reset-email">Registered Email</label>
            <div class="input-wrap">
              <span class="input-icon">📧</span>
              <input type="email" id="reset-email" class="form-input" placeholder="you@example.com" />
            </div>
          </div>
          <button class="btn btn-outline btn-lg btn-full" id="reset-request-btn">
            <span class="btn-icon">📤</span> Request Token
          </button>
          <div class="form-message" id="reset-request-msg"></div>

          <div class="form-divider">
            <span>then</span>
          </div>

          <div class="form-group">
            <label class="form-label" for="reset-token">Reset Token</label>
            <div class="input-wrap">
              <span class="input-icon">🎟️</span>
              <input type="text" id="reset-token" class="form-input" placeholder="Paste token from terminal" />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="reset-new-pw">New Password</label>
            <div class="input-wrap">
              <span class="input-icon">🔑</span>
              <input type="password" id="reset-new-pw" class="form-input" placeholder="Enter new password" />
            </div>
          </div>
          <button class="btn btn-primary btn-lg btn-full" id="reset-confirm-btn">
            <span class="btn-icon">🔄</span> Change Password
          </button>
          <div class="form-message" id="reset-confirm-msg"></div>
        </div>
      </div>
    </div>
  `;
}

function bindLoggedInEvents(container) {
  container.querySelector('#logout-btn')?.addEventListener('click', () => {
    clearToken();
    state.clear();
    navigateTo('/login');
    renderLoginPage(container);
  });
}

function bindAuthEvents(container) {
  // Tab switching
  const tabs = container.querySelectorAll('.auth-tab');
  const contents = container.querySelectorAll('.auth-tab-content');
  const indicator = container.querySelector('.auth-tab-indicator');

  function activateTab(tabName) {
    tabs.forEach((t, i) => {
      const isActive = t.dataset.tab === tabName;
      t.classList.toggle('active', isActive);
      if (isActive && indicator) {
        indicator.style.transform = `translateX(${i * 100}%)`;
      }
    });
    contents.forEach(c => {
      c.classList.toggle('active', c.id === `tab-${tabName}`);
    });
  }

  tabs.forEach(tab => {
    tab.addEventListener('click', () => activateTab(tab.dataset.tab));
  });

  // Login
  container.querySelector('#login-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const msg = container.querySelector('#login-msg');
    const btn = container.querySelector('#login-submit');
    const email = container.querySelector('#login-email').value.trim();
    const password = container.querySelector('#login-password').value;

    if (!email || !password) return showMsg(msg, 'Please fill in all fields', 'error');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Signing in...';

    try {
      await login(email, password);
      showMsg(msg, 'Login successful! Redirecting...', 'success');
      setTimeout(() => navigateTo('/resume'), 600);
    } catch (err) {
      showMsg(msg, err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span class="btn-icon">→</span> Sign In';
    }
  });

  // Signup
  container.querySelector('#signup-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const msg = container.querySelector('#signup-msg');
    const btn = container.querySelector('#signup-submit');
    const name = container.querySelector('#signup-name').value.trim();
    const email = container.querySelector('#signup-email').value.trim();
    const password = container.querySelector('#signup-password').value;

    if (!name || !email || !password) return showMsg(msg, 'Please fill in all fields', 'error');

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Creating account...';

    try {
      await signup(name, email, password);
      showMsg(msg, 'Account created! Switch to Login tab.', 'success');
    } catch (err) {
      showMsg(msg, err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span class="btn-icon">✨</span> Create Account';
    }
  });

  // Forgot Password
  container.querySelector('#reset-request-btn')?.addEventListener('click', async () => {
    const msg = container.querySelector('#reset-request-msg');
    const email = container.querySelector('#reset-email').value.trim();
    if (!email) return showMsg(msg, 'Enter your email', 'error');

    try {
      await forgotPassword(email);
      showMsg(msg, 'Token generated! Check your backend terminal.', 'success');
    } catch (err) {
      showMsg(msg, err.message, 'error');
    }
  });

  // Reset Password
  container.querySelector('#reset-confirm-btn')?.addEventListener('click', async () => {
    const msg = container.querySelector('#reset-confirm-msg');
    const token = container.querySelector('#reset-token').value.trim();
    const newPw = container.querySelector('#reset-new-pw').value;

    if (!token || !newPw) return showMsg(msg, 'Fill in both fields', 'error');

    try {
      await resetPassword(token, newPw);
      showMsg(msg, 'Password updated! Switch to Login tab.', 'success');
    } catch (err) {
      showMsg(msg, err.message, 'error');
    }
  });
}

function showMsg(el, text, type) {
  if (!el) return;
  el.textContent = text;
  el.className = `form-message ${type}`;
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 5000);
}
