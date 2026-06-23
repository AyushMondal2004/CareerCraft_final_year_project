/* =============================================
   CareerCraft AI — Main Application Entry
   SPA Router + Page rendering + Home animations
   ============================================= */

import './styles/index.css';
import './styles/home.css';
import './styles/pages.css';

import { registerRoute, initRouter, getCurrentRoute } from './router.js';
import { renderHomePage } from './pages/home.js';
import { renderLoginPage } from './pages/login.js';
import { renderResumePage } from './pages/resume.js';
import { renderJobPage } from './pages/job.js';
import { renderGapPage } from './pages/gap.js';
import { renderCoverLetterPage } from './pages/cover-letter.js';
import { renderStudyPlanPage } from './pages/study-plan.js';
import { renderInterviewPage } from './pages/interview.js';
import { renderLinkedinPage } from './pages/linkedin.js';
import { isLoggedIn } from './api.js';

// ── Typewriter Effect ──
class Typewriter {
  constructor(element, words, opts = {}) {
    this.el = element;
    this.words = words;
    this.wordIndex = 0;
    this.charIndex = 0;
    this.isDeleting = false;
    this.typeSpeed = opts.typeSpeed || 80;
    this.deleteSpeed = opts.deleteSpeed || 45;
    this.pauseTime = opts.pauseTime || 2000;
    this.loop = opts.loop !== undefined ? opts.loop : true;
    this._stopped = false;
    this.tick();
  }

  stop() { this._stopped = true; }

  tick() {
    if (this._stopped) return;
    const currentWord = this.words[this.wordIndex];
    const displayed = currentWord.substring(0, this.charIndex);
    this.el.textContent = displayed;

    let delay = this.isDeleting ? this.deleteSpeed : this.typeSpeed;

    if (!this.isDeleting && this.charIndex === currentWord.length) {
      delay = this.pauseTime;
      this.isDeleting = true;
    } else if (this.isDeleting && this.charIndex === 0) {
      this.isDeleting = false;
      this.wordIndex = (this.wordIndex + 1) % this.words.length;
      delay = 400;
    }

    if (this.isDeleting) {
      this.charIndex--;
    } else {
      this.charIndex++;
    }

    if (this.loop || this.wordIndex < this.words.length - 1 || this.charIndex <= currentWord.length) {
      setTimeout(() => this.tick(), delay);
    }
  }
}

// ── Scroll Reveal (IntersectionObserver) ──
function initScrollReveals() {
  const reveals = document.querySelectorAll('.reveal');
  if (!reveals.length) return;

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, {
    threshold: 0.12,
    rootMargin: '0px 0px -40px 0px'
  });

  reveals.forEach(el => observer.observe(el));
}

// ── Animated Counters ──
function initCounters() {
  const counters = document.querySelectorAll('[data-count]');
  if (!counters.length) return;

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        animateCounter(entry.target);
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.5 });

  counters.forEach(el => observer.observe(el));
}

function animateCounter(el) {
  const target = parseInt(el.dataset.count, 10);
  const suffix = el.dataset.suffix || '';
  const duration = 1800;
  const startTime = performance.now();

  function update(currentTime) {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    const current = Math.round(eased * target);
    el.textContent = current + suffix;
    if (progress < 1) requestAnimationFrame(update);
  }
  requestAnimationFrame(update);
}

// ── Sticky Nav ──
function initNav() {
  const nav = document.getElementById('nav');
  if (!nav) return;

  let ticking = false;
  window.addEventListener('scroll', () => {
    if (!ticking) {
      requestAnimationFrame(() => {
        nav.classList.toggle('scrolled', window.scrollY > 60);
        ticking = false;
      });
      ticking = true;
    }
  }, { passive: true });
}

// ── Smooth Scroll for In-page Anchors ──
function initSmoothScroll() {
  document.addEventListener('click', (e) => {
    const anchor = e.target.closest('a[href^="#"]');
    if (!anchor) return;

    const href = anchor.getAttribute('href');
    // Skip SPA route hashes like #/ or #/login
    if (href.startsWith('#/')) return;
    if (href === '#') return;

    const target = document.querySelector(href);
    if (target) {
      e.preventDefault();
      const navHeight = document.getElementById('nav')?.offsetHeight || 0;
      const targetPos = target.getBoundingClientRect().top + window.scrollY - navHeight - 20;
      window.scrollTo({ top: targetPos, behavior: 'smooth' });
    }
  });
}

// ── Parallax Orbs ──
function initParallaxOrbs() {
  const hero = document.querySelector('.hero');
  const orbs = document.querySelectorAll('.hero-orb');
  if (!hero || !orbs.length) return;

  hero.addEventListener('mousemove', (e) => {
    const rect = hero.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;

    orbs.forEach((orb, i) => {
      const factor = (i + 1) * 15;
      orb.style.transform = `translate(${x * factor}px, ${y * factor}px)`;
    });
  });

  hero.addEventListener('mouseleave', () => {
    orbs.forEach(orb => {
      orb.style.transform = 'translate(0, 0)';
      orb.style.transition = 'transform 0.6s var(--ease-out)';
      setTimeout(() => { orb.style.transition = ''; }, 600);
    });
  });
}

// ── Feature Card Tilt ──
function initCardTilt() {
  const cards = document.querySelectorAll('.feature-card');
  cards.forEach(card => {
    card.addEventListener('mousemove', (e) => {
      const rect = card.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width;
      const y = (e.clientY - rect.top) / rect.height;
      const rotateX = (y - 0.5) * -8;
      const rotateY = (x - 0.5) * 8;
      card.style.transform = `perspective(800px) translateY(-6px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
    });

    card.addEventListener('mouseleave', () => {
      card.style.transform = '';
      card.style.transition = 'all 0.4s var(--ease-out)';
      setTimeout(() => { card.style.transition = ''; }, 400);
    });
  });
}

// ── Home-Page Post-Render Hooks ──
let typewriterInstance = null;

function initHomeAnimations() {
  // Typewriter
  const typewriterEl = document.getElementById('typewriter-text');
  if (typewriterEl) {
    typewriterInstance = new Typewriter(typewriterEl, [
      'Co-Pilot',
      'Resume Builder',
      'Interview Coach',
      'Gap Analyzer',
      'Study Planner',
    ], {
      typeSpeed: 70,
      deleteSpeed: 40,
      pauseTime: 2200,
    });
  }

  initScrollReveals();
  initCounters();
  initParallaxOrbs();
  initCardTilt();
}

function cleanupHome() {
  if (typewriterInstance) {
    typewriterInstance.stop();
    typewriterInstance = null;
  }
}

// ── Nav Mode Switching ──
function updateNav(route) {
  const homeLinks = document.getElementById('nav-home-links');
  const appLinks = document.getElementById('nav-app-links');
  const nav = document.getElementById('nav');

  const isAppPage = route !== '/' && route !== '';

  if (homeLinks) homeLinks.style.display = isAppPage ? 'none' : '';
  if (appLinks) appLinks.style.display = isAppPage ? '' : 'none';

  // Always show scrolled nav on app pages
  if (isAppPage) {
    nav?.classList.add('scrolled');
  }

  // Update active app link
  if (isAppPage) {
    document.querySelectorAll('.nav-app-link').forEach(link => {
      link.classList.toggle('active', link.dataset.route === route);
    });
  }
}

// ── Register Routes ──
registerRoute('/', (container) => {
  renderHomePage(container);
  // Defer animations to next frame so DOM is ready
  requestAnimationFrame(() => {
    initHomeAnimations();
  });
  return cleanupHome;
});

registerRoute('/login', (container) => {
  renderLoginPage(container);
});

registerRoute('/resume', (container) => {
  renderResumePage(container);
});

registerRoute('/job', (container) => {
  renderJobPage(container);
});

registerRoute('/gap', (container) => {
  renderGapPage(container);
});

registerRoute('/cover-letter', (container) => {
  renderCoverLetterPage(container);
});

registerRoute('/study-plan', (container) => {
  renderStudyPlanPage(container);
});

registerRoute('/interview', (container) => {
  return renderInterviewPage(container);
});

registerRoute('/linkedin', (container) => {
  renderLinkedinPage(container);
});

// ── Boot ──
document.addEventListener('DOMContentLoaded', () => {
  const appContainer = document.getElementById('app');

  initNav();
  initSmoothScroll();

  // Update nav on route change
  const originalHashChange = () => {
    const route = getCurrentRoute();
    updateNav(route);
  };

  window.addEventListener('hashchange', originalHashChange);

  // Init router
  initRouter(appContainer);

  // Initial nav state
  originalHashChange();
});
