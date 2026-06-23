/* =============================================
   CareerCraft AI — Hash-Based SPA Router
   Simple client-side routing with transitions
   ============================================= */

const routes = {};
let currentCleanup = null;

export function registerRoute(hash, renderFn) {
  routes[hash] = renderFn;
}

export function navigateTo(hash) {
  window.location.hash = hash;
}

export function getCurrentRoute() {
  return window.location.hash.slice(1) || '/';
}

export function initRouter(container) {
  async function handleRoute() {
    const route = getCurrentRoute();
    const renderFn = routes[route] || routes['/'];

    if (!renderFn) {
      container.innerHTML = '<div class="page-container"><h1>404 — Page Not Found</h1></div>';
      return;
    }

    // Cleanup previous page
    if (currentCleanup && typeof currentCleanup === 'function') {
      currentCleanup();
      currentCleanup = null;
    }

    // Fade out
    container.style.opacity = '0';
    container.style.transform = 'translateY(12px)';

    await new Promise(r => setTimeout(r, 150));

    // Render new page
    const result = renderFn(container);

    // If render returns a cleanup function, store it
    if (result && typeof result === 'function') {
      currentCleanup = result;
    } else if (result && typeof result.then === 'function') {
      const cleanup = await result;
      if (typeof cleanup === 'function') currentCleanup = cleanup;
    }

    // Scroll to top
    window.scrollTo(0, 0);

    // Fade in
    requestAnimationFrame(() => {
      container.style.opacity = '1';
      container.style.transform = 'translateY(0)';
    });
  }

  // Style the container for transitions
  container.style.transition = 'opacity 0.2s var(--ease-out), transform 0.2s var(--ease-out)';

  window.addEventListener('hashchange', handleRoute);
  handleRoute();
}
