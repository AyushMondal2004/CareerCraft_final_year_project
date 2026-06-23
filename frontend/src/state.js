/* =============================================
   CareerCraft AI — Simple State Manager
   Reactive state with localStorage persistence
   ============================================= */

const STATE_KEY = 'cc_state';

// Default state
const defaults = {
  resumeId: null,
  jobId: null,
  matchId: null,
  resumeData: null,   // { name, skills }
  jobData: null,       // { title, company, required_skills }
};

// Load from localStorage
function load() {
  try {
    const raw = localStorage.getItem(STATE_KEY);
    return raw ? { ...defaults, ...JSON.parse(raw) } : { ...defaults };
  } catch {
    return { ...defaults };
  }
}

let _state = load();
const _listeners = new Set();

function save() {
  localStorage.setItem(STATE_KEY, JSON.stringify(_state));
}

// ── Public API ──
export const state = {
  get(key) {
    return _state[key];
  },

  set(key, value) {
    _state[key] = value;
    save();
    _listeners.forEach(fn => fn(key, value));
  },

  setMany(obj) {
    Object.assign(_state, obj);
    save();
    _listeners.forEach(fn => fn(null, obj));
  },

  getAll() {
    return { ..._state };
  },

  clear() {
    _state = { ...defaults };
    save();
    _listeners.forEach(fn => fn(null, null));
  },

  onChange(fn) {
    _listeners.add(fn);
    return () => _listeners.delete(fn);
  },
};
