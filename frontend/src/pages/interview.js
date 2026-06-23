/* =============================================
   CareerCraft AI — Mock Interview Page
   Interactive AI-powered interview simulator
   ============================================= */

import { startInterview, submitAnswer, endInterview, isLoggedIn } from '../api.js';
import { state } from '../state.js';
import { renderAuthGate } from './resume.js';

// ── Voice Mode State & Wrappers ──
let voiceModeEnabled = false;
let recognition = null;
let currentUtterance = null;
let isListening = false;

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const isSpeechSupported = !!SpeechRecognition;

function initSpeechRecognition() {
  if (!isSpeechSupported || recognition) return;
  recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = 'en-US';
}

function speakText(text) {
  stopSpeaking();
  if (!voiceModeEnabled) return;

  // Clean text from symbols/emojis
  const cleanText = text.replace(/⭐|👍|📝|⚠️|●|🎤|🏁|💻|🤝|🤖|👤/g, '').trim();
  
  currentUtterance = new SpeechSynthesisUtterance(cleanText);

  // Pick a natural English voice if available
  const voices = window.speechSynthesis.getVoices();
  const voice = voices.find(v => 
    v.lang.startsWith('en') && 
    (v.name.includes('Natural') || v.name.includes('Google') || v.name.includes('Microsoft'))
  ) || voices.find(v => v.lang.startsWith('en')) || voices[0];

  if (voice) {
    currentUtterance.voice = voice;
  }

  currentUtterance.rate = 1.0;
  currentUtterance.pitch = 1.0;

  if (isListening && recognition) {
    try {
      recognition.stop();
    } catch (e) {}
  }

  window.speechSynthesis.speak(currentUtterance);
}

function stopSpeaking() {
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
  currentUtterance = null;
}

export function renderInterviewPage(container) {
  if (!isLoggedIn()) {
    container.innerHTML = renderAuthGate('Mock Interview');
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
          <span class="page-title-icon">🎤</span>
          Mock Interview
        </h1>
        <p class="text-body-lg page-subtitle">Practice with an adaptive AI interviewer that asks context-aware questions and grades your answers in real-time.</p>
      </div>

      <div class="iv-layout" id="iv-layout">
        ${!hasBoth ? renderPrereqs(resumeId, jobId) : renderSetupUI()}
      </div>
    </div>
  `;

  if (hasBoth) bindSetupEvents(container);

  // Return router cleanup function
  return () => {
    stopSpeaking();
    if (recognition) {
      try {
        recognition.stop();
      } catch (e) {}
      recognition = null;
      isListening = false;
    }
  };
}

/* ── Prerequisites ── */
function renderPrereqs(resumeId, jobId) {
  return `
    <div class="gap-prereq glass">
      <h3 class="text-title" style="margin-bottom: var(--space-6); text-align: center;">Prerequisites Required</h3>
      <div class="prereq-checklist">
        <div class="prereq-item ${resumeId ? 'prereq-done' : 'prereq-missing'}">
          <span class="prereq-icon">${resumeId ? '✅' : '❌'}</span>
          <div class="prereq-info">
            <span class="prereq-label">Resume Uploaded</span>
            <span class="prereq-detail">${resumeId ? 'Ready for interview' : 'Not uploaded yet'}</span>
          </div>
          ${!resumeId ? '<a href="#/resume" class="btn btn-outline btn-sm">Upload →</a>' : ''}
        </div>
        <div class="prereq-item ${jobId ? 'prereq-done' : 'prereq-missing'}">
          <span class="prereq-icon">${jobId ? '✅' : '❌'}</span>
          <div class="prereq-info">
            <span class="prereq-label">Job Description Parsed</span>
            <span class="prereq-detail">${jobId ? 'Ready for interview' : 'Not parsed yet'}</span>
          </div>
          ${!jobId ? '<a href="#/job" class="btn btn-outline btn-sm">Add Job →</a>' : ''}
        </div>
      </div>
    </div>
  `;
}

/* ── Setup UI ── */
function renderSetupUI() {
  const jobData = state.get('jobData');

  return `
    <div class="iv-setup-card glass">
      <div class="iv-setup-header">
        <div class="iv-setup-icon">🎯</div>
        <div>
          <h3 class="text-title">Start Your Interview</h3>
          <p class="text-caption">${jobData?.title || 'Target Role'}${jobData?.company ? ` @ ${jobData.company}` : ''}</p>
        </div>
      </div>

      <div class="form-group" style="margin-top: var(--space-6);">
        <label class="form-label">Interview Type</label>
        <div class="iv-type-selector">
          <label class="iv-type-option">
            <input type="radio" name="iv-type" value="technical" checked />
            <div class="iv-type-card glass">
              <span class="iv-type-icon">💻</span>
              <span class="iv-type-name">Technical</span>
              <span class="iv-type-desc">Coding, system design, architecture</span>
            </div>
          </label>
          <label class="iv-type-option">
            <input type="radio" name="iv-type" value="hr" />
            <div class="iv-type-card glass">
              <span class="iv-type-icon">🤝</span>
              <span class="iv-type-name">HR / Behavioral</span>
              <span class="iv-type-desc">Culture fit, motivation, goals</span>
            </div>
          </label>
        </div>
      </div>

      <div class="form-group" style="margin-top: var(--space-4);">
        <label class="form-label">Difficulty Level</label>
        <div class="iv-difficulty-selector">
          <label class="iv-diff-option">
            <input type="radio" name="iv-diff" value="easy" />
            <div class="iv-diff-card glass diff-easy">
              <span class="iv-diff-dot">🟢</span>
              <span class="iv-diff-name">Easy</span>
            </div>
          </label>
          <label class="iv-diff-option">
            <input type="radio" name="iv-diff" value="medium" checked />
            <div class="iv-diff-card glass diff-medium">
              <span class="iv-diff-dot">🟡</span>
              <span class="iv-diff-name">Medium</span>
            </div>
          </label>
          <label class="iv-diff-option">
            <input type="radio" name="iv-diff" value="hard" />
            <div class="iv-diff-card glass diff-hard">
              <span class="iv-diff-dot">🔴</span>
              <span class="iv-diff-name">Hard</span>
            </div>
          </label>
        </div>
      </div>

      <div class="form-group" style="margin-top: var(--space-4);">
        <label class="iv-voice-setup-option" id="iv-voice-setup-label-container">
          <input type="checkbox" id="iv-voice-mode-toggle" ${voiceModeEnabled ? 'checked' : ''} />
          <span class="iv-voice-setup-label">Enable Voice Mode (AI speaks questions, click Mic to answer)</span>
        </label>
      </div>

      <button class="btn btn-primary btn-lg btn-full" id="iv-start-btn" style="margin-top: var(--space-6);">
        <span class="btn-icon">🎤</span> Start Interview
      </button>
      <div class="form-message" id="iv-setup-msg"></div>
    </div>
  `;
}

/* ── Bind Setup ── */
function bindSetupEvents(container) {
  const startBtn = container.querySelector('#iv-start-btn');
  const msg = container.querySelector('#iv-setup-msg');

  startBtn?.addEventListener('click', async () => {
    const type = container.querySelector('input[name="iv-type"]:checked')?.value || 'technical';
    const difficulty = container.querySelector('input[name="iv-diff"]:checked')?.value || 'medium';
    const voiceToggle = container.querySelector('#iv-voice-mode-toggle');
    voiceModeEnabled = voiceToggle ? voiceToggle.checked : false;
    const resumeId = state.get('resumeId');
    const jobId = state.get('jobId');

    startBtn.disabled = true;
    startBtn.innerHTML = '<span class="spinner"></span> Starting interview...';

    try {
      const data = await startInterview(resumeId, jobId, type, difficulty);
      renderLiveInterview(container.querySelector('#iv-layout'), data);
    } catch (err) {
      showMsg(msg, `Failed: ${err.message}`, 'error');
      startBtn.disabled = false;
      startBtn.innerHTML = '<span class="btn-icon">🎤</span> Start Interview';
    }
  });
}

/* ── Live Interview ── */
function renderLiveInterview(layout, data) {
  const { interview_id, interview_type, question, difficulty } = data;

  layout.innerHTML = `
    <!-- Status Bar -->
    <div class="iv-status-bar glass">
      <div class="iv-status-left">
        <span class="iv-status-live">● LIVE</span>
        <span class="iv-status-type">${interview_type === 'technical' ? '💻 Technical' : '🤝 HR'} Interview (${esc(difficulty || 'medium')})</span>
      </div>
      <div class="iv-status-right">
        <button class="iv-voice-toggle ${voiceModeEnabled ? 'voice-enabled' : ''}" id="iv-voice-toggle" title="${voiceModeEnabled ? 'Mute AI Voice' : 'Unmute AI Voice'}">
          <span class="voice-icon">${voiceModeEnabled ? '🔊' : '🔇'}</span>
        </button>
        <span class="iv-status-count" id="iv-q-count">Question 1</span>
        <button class="btn btn-outline btn-sm iv-end-btn" id="iv-end-btn">
          <span class="btn-icon">🏁</span> End Interview
        </button>
      </div>
    </div>

    <!-- Chat Area -->
    <div class="iv-chat" id="iv-chat">
      <div class="iv-msg iv-msg-ai iv-msg-enter">
        <div class="iv-msg-avatar">🤖</div>
        <div class="iv-msg-body">
          <div class="iv-msg-topic">${esc(question.topic)}</div>
          <div class="iv-msg-text">${esc(question.text)}</div>
        </div>
      </div>
    </div>

    <!-- Answer Input -->
    <div class="iv-input-area glass" id="iv-input-area">
      <div class="iv-input-row">
        <textarea class="iv-answer-input" id="iv-answer" rows="4" placeholder="${isSpeechSupported ? 'Type or click the mic to speak your answer...' : 'Type your answer here...'}"></textarea>
        ${isSpeechSupported ? `
          <button class="iv-mic-btn" id="iv-mic-btn" type="button" title="Speak Answer">
            <div class="iv-mic-icon-wrap">
              <span class="iv-mic-icon">🎤</span>
            </div>
            <div class="iv-mic-ripple"></div>
          </button>
        ` : ''}
      </div>
      <div class="iv-input-footer">
        <span class="iv-input-hint" id="iv-input-hint">Press Ctrl+Enter to submit</span>
        <button class="btn btn-primary" id="iv-submit-btn">
          <span class="btn-icon">→</span> Submit Answer
        </button>
      </div>
    </div>

    <!-- Results (hidden) -->
    <div id="iv-summary" style="display:none;"></div>
  `;

  bindLiveEvents(layout, interview_id, interview_type);
  
  // Speak the first question
  speakText(question.text);
}

/* ── Bind Live Interview Events ── */
function bindLiveEvents(layout, interviewId, interviewType) {
  const chat = layout.querySelector('#iv-chat');
  const answerInput = layout.querySelector('#iv-answer');
  const submitBtn = layout.querySelector('#iv-submit-btn');
  const endBtn = layout.querySelector('#iv-end-btn');
  const qCount = layout.querySelector('#iv-q-count');
  const inputArea = layout.querySelector('#iv-input-area');
  const summaryDiv = layout.querySelector('#iv-summary');
  
  const voiceToggleBtn = layout.querySelector('#iv-voice-toggle');
  const micBtn = layout.querySelector('#iv-mic-btn');

  let questionNum = 1;

  // Submit answer
  async function handleSubmit() {
    const answer = answerInput.value.trim();
    if (!answer) return;

    // Stop speaking & listening during submission
    stopSpeaking();
    if (isListening && recognition) {
      recognition.stop();
    }

    // Add user message to chat
    appendMessage(chat, 'user', answer);
    answerInput.value = '';
    answerInput.disabled = true;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner"></span> Grading...';

    try {
      const data = await submitAnswer(interviewId, answer);

      // Add feedback message
      appendFeedback(chat, data.feedback);

      questionNum = (data.questions_answered || questionNum) + 1;
      qCount.textContent = `Question ${questionNum}`;

      // Add next question
      if (data.next_question) {
        setTimeout(() => {
          appendQuestion(chat, data.next_question);
          chat.scrollTop = chat.scrollHeight;
          speakText(data.next_question.text);
        }, 800);
      }

    } catch (err) {
      appendMessage(chat, 'system', `Error: ${err.message}`);
    } finally {
      answerInput.disabled = false;
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<span class="btn-icon">→</span> Submit Answer';
      answerInput.focus();
      chat.scrollTop = chat.scrollHeight;
    }
  }

  submitBtn.addEventListener('click', handleSubmit);
  answerInput.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'Enter') {
      e.preventDefault();
      handleSubmit();
    }
  });

  answerInput.addEventListener('input', () => {
    stopSpeaking();
  });

  // End interview
  endBtn.addEventListener('click', async () => {
    stopSpeaking();
    if (isListening && recognition) {
      recognition.stop();
    }
    
    endBtn.disabled = true;
    endBtn.innerHTML = '<span class="spinner"></span>';

    try {
      const data = await endInterview(interviewId);
      inputArea.style.display = 'none';
      endBtn.style.display = 'none';

      // Show summary
      renderSummary(summaryDiv, data, interviewType);
      summaryDiv.style.display = 'block';
      summaryDiv.style.animation = 'slide-up 0.5s var(--ease-out) both';
      chat.scrollTop = chat.scrollHeight;

    } catch (err) {
      appendMessage(chat, 'system', `End failed: ${err.message}`);
      endBtn.disabled = false;
      endBtn.innerHTML = '<span class="btn-icon">🏁</span> End Interview';
    }
  });

  // Voice toggle event
  if (voiceToggleBtn) {
    voiceToggleBtn.addEventListener('click', () => {
      voiceModeEnabled = !voiceModeEnabled;
      voiceToggleBtn.classList.toggle('voice-enabled', voiceModeEnabled);
      const icon = voiceToggleBtn.querySelector('.voice-icon');
      if (icon) {
        icon.textContent = voiceModeEnabled ? '🔊' : '🔇';
      }
      voiceToggleBtn.setAttribute('title', voiceModeEnabled ? 'Mute AI Voice' : 'Unmute AI Voice');
      
      if (voiceModeEnabled) {
        const aiMsgs = chat.querySelectorAll('.iv-msg-ai');
        if (aiMsgs.length > 0) {
          const lastMsg = aiMsgs[aiMsgs.length - 1];
          const textEl = lastMsg.querySelector('.iv-msg-text');
          if (textEl) {
            speakText(textEl.textContent);
          }
        }
      } else {
        stopSpeaking();
      }
    });
  }

  // Speech Recognition Events & Setup
  function setupRecognitionEvents(textarea, micButton) {
    if (!recognition) return;

    recognition.onstart = () => {
      isListening = true;
      micButton.classList.add('listening');
      micButton.setAttribute('title', 'Stop Listening');
      textarea.placeholder = 'Listening... Speak now.';
    };

    recognition.onresult = (event) => {
      let finalTranscript = '';
      let interimTranscript = '';

      for (let i = event.resultIndex; i < event.results.length; ++i) {
        if (event.results[i].isFinal) {
          finalTranscript += event.results[i][0].transcript;
        } else {
          interimTranscript += event.results[i][0].transcript;
        }
      }

      const baseText = textarea.dataset.baseText || '';
      textarea.value = (baseText ? baseText + ' ' : '') + finalTranscript + interimTranscript;
      textarea.scrollTop = textarea.scrollHeight;
    };

    recognition.onerror = (event) => {
      console.error('Speech recognition error:', event.error);
      stopListeningUI(textarea, micButton);
    };

    recognition.onend = () => {
      stopListeningUI(textarea, micButton);
    };
  }

  function stopListeningUI(textarea, micButton) {
    isListening = false;
    if (micButton) {
      micButton.classList.remove('listening');
      micButton.setAttribute('title', 'Speak Answer');
    }
    if (textarea) {
      textarea.placeholder = isSpeechSupported ? 'Type or click the mic to speak your answer...' : 'Type your answer here...';
    }
  }

  if (micBtn && isSpeechSupported) {
    initSpeechRecognition();
    setupRecognitionEvents(answerInput, micBtn);
    micBtn.addEventListener('click', () => {
      if (!recognition) {
        initSpeechRecognition();
        setupRecognitionEvents(answerInput, micBtn);
      }
      if (!recognition) return;

      if (isListening) {
        recognition.stop();
      } else {
        stopSpeaking();
        answerInput.dataset.baseText = answerInput.value.trim();
        try {
          recognition.start();
        } catch (e) {
          console.error('Failed to start speech recognition:', e);
        }
      }
    });
  }
}

/* ── Chat Message Helpers ── */
function appendMessage(chat, type, text) {
  const div = document.createElement('div');
  if (type === 'user') {
    div.className = 'iv-msg iv-msg-user iv-msg-enter';
    div.innerHTML = `
      <div class="iv-msg-body">
        <div class="iv-msg-text">${esc(text)}</div>
      </div>
      <div class="iv-msg-avatar">👤</div>
    `;
  } else {
    div.className = 'iv-msg iv-msg-system iv-msg-enter';
    div.innerHTML = `<div class="iv-msg-body"><div class="iv-msg-text">${esc(text)}</div></div>`;
  }
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

function appendQuestion(chat, q) {
  const div = document.createElement('div');
  div.className = 'iv-msg iv-msg-ai iv-msg-enter';
  div.innerHTML = `
    <div class="iv-msg-avatar">🤖</div>
    <div class="iv-msg-body">
      <div class="iv-msg-topic">${esc(q.topic)}</div>
      <div class="iv-msg-text">${esc(q.text)}</div>
    </div>
  `;
  chat.appendChild(div);
}

function appendFeedback(chat, fb) {
  const ratingColor = fb.rating >= 8 ? 'var(--emerald-400)' :
                      fb.rating >= 6 ? 'var(--primary-400)' :
                      fb.rating >= 4 ? 'var(--amber-400)' : 'var(--rose-400)';

  const div = document.createElement('div');
  div.className = 'iv-msg iv-msg-feedback iv-msg-enter';
  div.innerHTML = `
    <div class="iv-msg-avatar">📝</div>
    <div class="iv-msg-body">
      <div class="iv-feedback-header">
        <span class="iv-feedback-rating" style="color: ${ratingColor};">${fb.rating}/10</span>
        <span class="iv-feedback-label">AI Feedback</span>
      </div>
      <div class="iv-msg-text">${esc(fb.feedback)}</div>
      ${fb.sample_answer ? `
        <details class="iv-sample-answer">
          <summary>View ideal answer</summary>
          <p>${esc(fb.sample_answer)}</p>
        </details>
      ` : ''}
    </div>
  `;
  chat.appendChild(div);
}

/* ── Summary ── */
function renderSummary(container, data, type) {
  const avgColor = data.average_score >= 8 ? 'var(--emerald-400)' :
                   data.average_score >= 6 ? 'var(--primary-400)' :
                   data.average_score >= 4 ? 'var(--amber-400)' : 'var(--rose-400)';

  const topicHTML = data.topic_averages ? Object.entries(data.topic_averages).map(([topic, avg]) => {
    const barWidth = (avg / 10) * 100;
    const barColor = avg >= 8 ? 'var(--emerald-400)' : avg >= 6 ? 'var(--primary-400)' : avg >= 4 ? 'var(--amber-400)' : 'var(--rose-400)';
    return `
      <div class="iv-topic-row">
        <span class="iv-topic-name">${esc(topic)}</span>
        <div class="iv-topic-bar-wrap">
          <div class="iv-topic-bar" style="width: ${barWidth}%; background: ${barColor};"></div>
        </div>
        <span class="iv-topic-score" style="color: ${barColor};">${avg}/10</span>
      </div>
    `;
  }).join('') : '';

  const scoreCards = (data.scores || []).map((s, i) => `
    <div class="iv-score-row">
      <span class="iv-score-num">Q${s.q_num}</span>
      <span class="iv-score-topic">${esc(s.topic)}</span>
      <span class="iv-score-val" style="color: ${s.rating >= 7 ? 'var(--emerald-400)' : s.rating >= 5 ? 'var(--amber-400)' : 'var(--rose-400)'};">${s.rating}/10</span>
    </div>
  `).join('');

  container.innerHTML = `
    <div class="iv-summary-card glass">
      <div class="iv-summary-header">
        <h2 class="text-title">Interview Complete</h2>
        <span class="iv-summary-perf">${data.performance || '—'}</span>
      </div>

      <div class="iv-summary-stats">
        <div class="iv-summary-stat">
          <span class="iv-summary-stat-value" style="color: ${avgColor};">${data.average_score}</span>
          <span class="iv-summary-stat-label">Avg Score</span>
        </div>
        <div class="iv-summary-stat">
          <span class="iv-summary-stat-value">${data.total_questions}</span>
          <span class="iv-summary-stat-label">Questions</span>
        </div>
        <div class="iv-summary-stat">
          <span class="iv-summary-stat-value">${type === 'technical' ? '💻' : '🤝'}</span>
          <span class="iv-summary-stat-label">${type === 'technical' ? 'Technical' : 'HR'}</span>
        </div>
      </div>

      ${topicHTML ? `
        <div class="iv-topic-section">
          <h4 class="iv-section-title">Performance by Topic</h4>
          ${topicHTML}
        </div>
      ` : ''}

      ${scoreCards ? `
        <div class="iv-scores-section">
          <h4 class="iv-section-title">Question Scores</h4>
          ${scoreCards}
        </div>
      ` : ''}

      <div class="iv-summary-actions">
        <button class="btn btn-primary btn-lg" onclick="location.hash='#/interview'">
          <span class="btn-icon">🔄</span> New Interview
        </button>
        <a href="#/cover-letter" class="btn btn-outline btn-lg">
          <span class="btn-icon">✍️</span> Write Cover Letter
        </a>
      </div>
    </div>
  `;
}

function esc(str) {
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
