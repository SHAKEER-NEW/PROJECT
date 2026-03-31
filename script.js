/* ==========================================================
   REALIFY AI – script.js
   Handles: char counter, form submit, pie chart, chatbot AJAX
   ========================================================== */

/* ── UTILS ── */
function qs(sel, scope) { return (scope || document).querySelector(sel); }
function qa(sel, scope) { return [...(scope || document).querySelectorAll(sel)]; }

/* ── MODAL SYSTEM ── */
function initModals() {
  const modalConfigs = [
    { btn: '#view-workflow-btn', modal: '#workflow-modal' },
    { btn: '#view-features-btn', modal: '#features-modal' },
    { btn: '#hero-features-btn', modal: '#features-modal' }
  ];

  modalConfigs.forEach(config => {
    const btn = qs(config.btn);
    const modal = qs(config.modal);
    if (!btn || !modal) return;

    const closeBtn = modal.querySelector('.modal-close');

    btn.addEventListener('click', (e) => {
      e.preventDefault();
      modal.classList.add('active');
    });

    if (closeBtn) {
      closeBtn.addEventListener('click', () => modal.classList.remove('active'));
    }

    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.remove('active');
    });
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      qa('.modal-overlay.active').forEach(m => m.classList.remove('active'));
    }
  });
}

/* ──────────────────────────────────────────────────────────
   PAGE 2 – ANALYZE FORM
────────────────────────────────────────────────────────── */
(function initAnalyzePage() {
  const textarea = qs('#news-text');
  const counter  = qs('#char-count');
  const form     = qs('#news-form');
  const btn      = qs('#submit-btn');

  if (!form) return; // not on analyze page

  // Character counter
  if (textarea && counter) {
    textarea.addEventListener('input', () => {
      const n = textarea.value.length;
      counter.textContent = n;
      counter.style.color = n > 4500 ? '#ef4444' : n > 3500 ? '#f59e0b' : '';
    });
  }

  // Submit loading state + validation
  form.addEventListener('submit', function (e) {
    const text = textarea ? textarea.value.trim() : '';
    if (text.length < 10) {
      e.preventDefault();
      showFormError('Please enter at least 10 characters to analyze.');
      return;
    }
    // Show loading state
    if (btn) {
      const btnText    = qs('.btn-text', btn);
      const btnLoading = qs('.btn-loading', btn);
      btn.disabled = true;
      if (btnText)    btnText.hidden    = true;
      if (btnLoading) btnLoading.hidden = false;
    }
  });

  function showFormError(msg) {
    let box = qs('.alert-box');
    if (!box) {
      box = document.createElement('div');
      box.className = 'alert-box';
      form.parentNode.insertBefore(box, form);
    }
    box.innerHTML = `<div class="alert-item">⚠️ ${msg}</div>`;
    box.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  // Animate weight bars on tips panel
  qa('.weight-bar').forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0';
    requestAnimationFrame(() => {
      setTimeout(() => { bar.style.transition = 'width 1s ease'; bar.style.width = target; }, 200);
    });
  });
})();


/* ──────────────────────────────────────────────────────────
   PAGE 1 – INTRO ANIMATIONS
────────────────────────────────────────────────────────── */
(function initIntroPage() {
  if (!document.body.classList.contains('page-intro')) return;

  // Scroll animation for feature cards
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity   = '1';
        entry.target.style.transform = 'translateY(0)';
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

  qa('.feature-card, .step-card').forEach((el, i) => {
    el.style.opacity   = '0';
    el.style.transform = 'translateY(28px)';
    el.style.transition = `opacity 0.55s ease ${i * 0.08}s, transform 0.55s ease ${i * 0.08}s`;
    observer.observe(el);
  });
})();


/* ──────────────────────────────────────────────────────────
   PAGE 3 – RESULTS (v2 Overhaul)
   ────────────────────────────────────────────────────────── */
(function initResultsPage() {
  if (!document.body.classList.contains('page-results')) return;

  /* ── Animate emotion bars ── */
  qa('.emo-fill').forEach(bar => {
    const target = bar.style.width;
    bar.style.width = '0';
    requestAnimationFrame(() => {
      setTimeout(() => {
        bar.style.transition = 'width 1.2s cubic-bezier(.34,1.56,.64,1)';
        bar.style.width      = target;
      }, 400);
    });
  });

  /* ── PIE CHART ── */
  initPieChart();

  /* ── CHATBOT ── */
  initChatbot();
})();


/* ── PIE CHART ──────────────────────────────────────────── */
function initPieChart() {
  const canvas = qs('#scorePieChart');
  if (!canvas) return;

  const data   = window.REALIFY_CHART;
  const label  = (window.REALIFY_LABEL || '').toLowerCase();
  if (!data) return;

  // Color palette for each source
  const COLORS = [
    { bg: 'rgba(59,130,246,0.85)',  border: '#3b82f6' },  // Fact Check
    { bg: 'rgba(99,102,241,0.85)',  border: '#6366f1' },  // Wikipedia
    { bg: 'rgba(124,58,237,0.85)', border: '#7c3aed' },  // Groq
    { bg: 'rgba(16,185,129,0.85)', border: '#10b981' },  // NewsAPI
    { bg: 'rgba(245,158,11,0.85)', border: '#f59e0b' },  // ML Model
  ];

  // Use weights as the pie slices (they always sum to 100)
  const chartData = {
    labels:   data.labels,
    datasets: [{
      data:            data.weights,
      backgroundColor: COLORS.map(c => c.bg),
      borderColor:     COLORS.map(c => c.border),
      borderWidth:     2,
      hoverOffset:     10,
    }]
  };

  const ctx = canvas.getContext('2d');
  new Chart(ctx, {
    type: 'doughnut',
    data: chartData,
    options: {
      responsive:       true,
      maintainAspectRatio: true,
      cutout:           '62%',
      animation: {
        animateRotate:  true,
        duration:       1200,
        easing:         'easeInOutQuart',
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const i     = ctx.dataIndex;
              const score = data.scores[i];
              const weight = data.weights[i];
              const signal = score > 0 ? '🟢 Positive' : score < 0 ? '🔴 Negative' : '⚪ Neutral';
              return [
                ` Weight: ${weight.toFixed(0)}%`,
                ` Score:  ${score.toFixed(2)}`,
                ` Signal: ${signal}`,
              ];
            }
          },
          backgroundColor: 'rgba(10,15,40,0.95)',
          borderColor:     'rgba(99,120,220,0.4)',
          borderWidth:     1,
          titleColor:      '#f1f5f9',
          bodyColor:       '#cbd5e1',
          padding:         12,
        }
      }
    }
  });

  // Build custom legend
  const legendEl = qs('#chart-legend');
  if (legendEl) {
    data.labels.forEach((lbl, i) => {
      const item = document.createElement('div');
      item.className = 'legend-item';

      const signVal = data.scores[i];
      const signStr = signVal > 0 ? '↑' : signVal < 0 ? '↓' : '–';

      item.innerHTML = `
        <div class="legend-dot" style="background:${COLORS[i].border}"></div>
        <span>${lbl} <span style="color:${COLORS[i].border};font-weight:700">${data.weights[i].toFixed(0)}%</span> ${signStr}</span>
      `;
      legendEl.appendChild(item);
    });
  }
}


/* ── CHATBOT ─────────────────────────────────────────────── */
function initChatbot() {
  const chatWindow = qs('#chat-window');
  const chatInput  = qs('#chat-input');
  const sendBtn    = qs('#chat-send-btn');
  const sendText   = qs('#chat-send-text');
  const sendLoad   = qs('#chat-send-loading');

  if (!chatWindow || !chatInput || !sendBtn) return;

  function appendMsg(text, role) {
    const isAI   = role === 'ai';
    const msgDiv = document.createElement('div');
    msgDiv.className = `chat-msg ${isAI ? 'ai-msg' : 'user-msg'}`;
    msgDiv.innerHTML = `
      <div class="chat-avatar">${isAI ? '🤖' : '🧑'}</div>
      <div class="chat-bubble">${escapeHtml(text)}</div>
    `;
    chatWindow.appendChild(msgDiv);
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function appendTyping() {
    const div = document.createElement('div');
    div.className = 'chat-msg ai-msg';
    div.id = 'typing-indicator';
    div.innerHTML = `
      <div class="chat-avatar">🤖</div>
      <div class="chat-bubble">
        <div class="typing-dots">
          <span></span><span></span><span></span>
        </div>
      </div>
    `;
    chatWindow.appendChild(div);
    chatWindow.scrollTop = chatWindow.scrollHeight;
  }

  function removeTyping() {
    const t = qs('#typing-indicator');
    if (t) t.remove();
  }

  function setLoading(isLoading) {
    sendBtn.disabled     = isLoading;
    chatInput.disabled   = isLoading;
    if (sendText) sendText.hidden  = isLoading;
    if (sendLoad) sendLoad.hidden  = !isLoading;
  }

  async function sendMessage() {
    const question = chatInput.value.trim();
    if (!question) return;

    chatInput.value = '';
    appendMsg(question, 'user');
    appendTyping();
    setLoading(true);

    try {
      const res  = await fetch('/chat', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ question }),
      });
      const json = await res.json();
      removeTyping();
      appendMsg(json.answer || 'Sorry, I had trouble responding.', 'ai');
    } catch (err) {
      removeTyping();
      appendMsg('⚠️ Network error — please try again.', 'ai');
    } finally {
      setLoading(false);
      chatInput.focus();
    }
  }

  sendBtn.addEventListener('click', sendMessage);
  chatInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });
}

/* ── Shared: smooth scroll for same-page anchor links ── */
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', function (e) {
    const target = document.querySelector(this.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth' });
    }
  });
});

/* ── Utility: escape HTML ── */
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/* ── Initialize ── */
document.addEventListener('DOMContentLoaded', () => {
  initModals();
});

console.log('REALIFY AI v2 – 3-page layout loaded ✅');
