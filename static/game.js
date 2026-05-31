/**
 * game.js — RETRIS Web Portal JS bridge
 * Handles: JWT auth, score submission, leaderboard polling, Pygbag integration
 */
'use strict';

const API = '';   // same origin as FastAPI

// ── JWT storage ──────────────────────────────────────────────────────────────
const Auth = {
  get token()    { return localStorage.getItem('retris_jwt'); },
  get username() { return localStorage.getItem('retris_username'); },
  get playerId() { return localStorage.getItem('retris_player_id'); },

  save(token, username, playerId) {
    localStorage.setItem('retris_jwt', token);
    localStorage.setItem('retris_username', username);
    localStorage.setItem('retris_player_id', playerId);
  },

  clear() {
    localStorage.removeItem('retris_jwt');
    localStorage.removeItem('retris_username');
    localStorage.removeItem('retris_player_id');
  },

  get isLoggedIn() { return !!this.token; },

  authHeader() {
    return this.token ? {'Authorization': `Bearer ${this.token}`} : {};
  }
};

// ── API helpers ──────────────────────────────────────────────────────────────
async function apiPost(path, body, auth = false) {
  const headers = {'Content-Type': 'application/json', ...(auth ? Auth.authHeader() : {})};
  const resp = await fetch(`${API}${path}`, {method: 'POST', headers, body: JSON.stringify(body)});
  return {ok: resp.ok, status: resp.status, data: await resp.json()};
}

async function apiGet(path, auth = false) {
  const headers = {...(auth ? Auth.authHeader() : {})};
  const resp = await fetch(`${API}${path}`, {headers});
  return {ok: resp.ok, status: resp.status, data: await resp.json()};
}

// ── Score submission bridge (called from Python via Pygbag window proxy) ─────
window.retrisSubmitScore = async function(score, level, lines, durationS) {
  if (!Auth.isLoggedIn) {
    showGuestScoreBanner(score);
    return;
  }
  const {ok, data} = await apiPost('/api/scores', {
    score: Math.round(score),
    level: Math.round(level),
    lines: Math.round(lines),
    duration_s: parseFloat(durationS),
  }, true);

  if (ok) {
    showScoreBanner(score, data.rank);
    refreshLeaderboard();
  }
};

// ── Auth UI ──────────────────────────────────────────────────────────────────
function renderAuthPanel() {
  const panel = document.getElementById('auth-panel');
  if (!panel) return;

  if (Auth.isLoggedIn) {
    panel.innerHTML = `
      <h2>Player</h2>
      <div class="player-stats">
        <div class="stat-row"><span class="label">NAME</span><span class="value">${Auth.username}</span></div>
      </div>
      <div id="my-stats"></div>
      <br>
      <button class="btn danger" onclick="logout()">LOG OUT</button>
    `;
    fetchMyStats();
  } else {
    panel.innerHTML = `
      <h2>Account</h2>
      <div class="auth-tabs">
        <button class="auth-tab active" onclick="showTab('login')">LOG IN</button>
        <button class="auth-tab" onclick="showTab('register')">REGISTER</button>
      </div>

      <div id="login-form">
        <div class="form-group"><label>EMAIL</label><input id="login-email" type="email" autocomplete="email"></div>
        <div class="form-group"><label>PASSWORD</label><input id="login-pass" type="password" autocomplete="current-password"></div>
        <button class="btn primary" onclick="login()">LOG IN</button>
        <div class="auth-error" id="login-error"></div>
      </div>

      <div id="register-form" class="hidden">
        <div class="form-group"><label>DISPLAY NAME</label><input id="reg-name" maxlength="32" placeholder="Your name here"></div>
        <div class="form-group"><label>EMAIL</label><input id="reg-email" type="email" autocomplete="email"></div>
        <div class="form-group"><label>PASSWORD</label><input id="reg-pass" type="password" autocomplete="new-password" placeholder="Min 8 characters"></div>
        <button class="btn primary" onclick="register()">CREATE ACCOUNT</button>
        <div class="auth-error" id="reg-error"></div>
      </div>

      <div class="guest-notice">
        <strong>Playing as guest</strong><br>
        Scores won't be saved to the leaderboard. Create a free account to compete!
      </div>
    `;
    // Enter key submits forms
    ['login-email','login-pass'].forEach(id => {
      document.getElementById(id)?.addEventListener('keydown', e => { if (e.key === 'Enter') login(); });
    });
    ['reg-name','reg-email','reg-pass'].forEach(id => {
      document.getElementById(id)?.addEventListener('keydown', e => { if (e.key === 'Enter') register(); });
    });
  }
}

function showTab(tab) {
  document.getElementById('login-form').classList.toggle('hidden', tab !== 'login');
  document.getElementById('register-form').classList.toggle('hidden', tab !== 'register');
  document.querySelectorAll('.auth-tab').forEach((el, i) => {
    el.classList.toggle('active', (i === 0) === (tab === 'login'));
  });
}

async function login() {
  const email = document.getElementById('login-email')?.value;
  const password = document.getElementById('login-pass')?.value;
  const errEl = document.getElementById('login-error');
  if (!email || !password) { errEl.textContent = 'Fill in all fields'; return; }

  const {ok, data} = await apiPost('/api/auth/login', {email, password});
  if (ok) {
    Auth.save(data.access_token, data.username, data.player_id);
    renderAuthPanel();
    refreshLeaderboard();
    updateHeaderAuth();
  } else {
    errEl.textContent = data.detail || 'Login failed';
  }
}

async function register() {
  const username = document.getElementById('reg-name')?.value?.trim();
  const email    = document.getElementById('reg-email')?.value;
  const password = document.getElementById('reg-pass')?.value;
  const errEl    = document.getElementById('reg-error');
  if (!username || !email || !password) { errEl.textContent = 'Fill in all fields'; return; }
  if (password.length < 8) { errEl.textContent = 'Password must be at least 8 characters'; return; }

  const {ok, data} = await apiPost('/api/auth/register', {username, email, password});
  if (ok) {
    Auth.save(data.access_token, data.username, data.player_id);
    renderAuthPanel();
    refreshLeaderboard();
    updateHeaderAuth();
  } else {
    errEl.textContent = data.detail || 'Registration failed';
  }
}

function logout() {
  Auth.clear();
  renderAuthPanel();
  updateHeaderAuth();
}

function updateHeaderAuth() {
  const el = document.getElementById('header-auth');
  if (!el) return;
  if (Auth.isLoggedIn) {
    el.innerHTML = `<span class="username">${Auth.username}</span>`;
  } else {
    el.innerHTML = `<span class="username muted">Guest</span>`;
  }
}

async function fetchMyStats() {
  if (!Auth.isLoggedIn) return;
  const {ok, data} = await apiGet('/api/players/me', true);
  if (!ok) return;
  const el = document.getElementById('my-stats');
  if (!el) return;
  el.innerHTML = `
    <div class="player-stats">
      <div class="stat-row"><span class="label">GAMES</span><span class="value">${data.games_played}</span></div>
      <div class="stat-row"><span class="label">BEST SCORE</span><span class="value">${data.best_score.toLocaleString()}</span></div>
    </div>
  `;
}

// ── Leaderboard ──────────────────────────────────────────────────────────────
let currentPeriod = 'daily';
let lbRefreshTimer = null;

async function refreshLeaderboard() {
  const url = `/api/scores/leaderboard?period=${currentPeriod}&limit=100`;
  const {ok, data} = await apiGet(url, Auth.isLoggedIn);
  if (!ok) return;

  const el = document.getElementById('lb-list');
  const dateEl = document.getElementById('lb-date');
  if (!el) return;

  if (dateEl) dateEl.textContent = data.date_label;

  if (data.entries.length === 0) {
    el.innerHTML = '<div class="lb-empty">No scores yet this period.<br>Be the first!</div>';
    return;
  }

  const rankClass = r => r === 1 ? 'gold' : r === 2 ? 'silver' : r === 3 ? 'bronze' : '';
  const rankLabel = r => r === 1 ? '🥇' : r === 2 ? '🥈' : r === 3 ? '🥉' : `${r}.`;

  let html = '';
  let myRankShown = false;
  const myId = Auth.playerId ? parseInt(Auth.playerId) : null;

  for (const e of data.entries) {
    const isMe = Auth.isLoggedIn && e.username === Auth.username;
    html += `
      <div class="lb-entry${isMe ? ' me' : ''}">
        <span class="lb-rank ${rankClass(e.rank)}">${rankLabel(e.rank)}</span>
        <span class="lb-name${isMe ? ' me' : ''}">${e.username}</span>
        <span class="lb-score">${e.score.toLocaleString()}</span>
      </div>`;
    if (isMe) myRankShown = true;
  }

  // Show player's rank if outside top 100
  if (Auth.isLoggedIn && !myRankShown && data.player_rank) {
    html += `<hr class="lb-separator">
      <div class="lb-my-rank">You: #${data.player_rank} — ${(data.player_score||0).toLocaleString()}</div>`;
  }

  el.innerHTML = html;

  const footer = document.getElementById('lb-footer');
  if (footer) footer.textContent = `${data.total_scores} players on the board`;
}

function setPeriod(period) {
  currentPeriod = period;
  document.querySelectorAll('.period-tab').forEach(el => {
    el.classList.toggle('active', el.dataset.period === period);
  });
  refreshLeaderboard();
}

// ── Score banners ────────────────────────────────────────────────────────────
function showScoreBanner(score, rank) {
  const el = document.getElementById('score-banner');
  if (!el) return;
  el.querySelector('.score-val').textContent = score.toLocaleString();
  el.querySelector('.score-lbl').textContent = rank ? `Rank #${rank} on the leaderboard!` : 'Score submitted!';
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 6000);
}

function showGuestScoreBanner(score) {
  const el = document.getElementById('score-banner');
  if (!el) return;
  el.querySelector('.score-val').textContent = score.toLocaleString();
  el.querySelector('.score-lbl').textContent = 'Create an account to save this score!';
  el.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; }, 8000);
}

function shareScore(score) {
  const text = `I scored ${score.toLocaleString()} on RETRIS! Can you beat me? ${location.href}`;
  navigator.clipboard?.writeText(text).then(() => alert('Score copied to clipboard! Share it anywhere.'));
}

// ── Pygbag game loading ──────────────────────────────────────────────────────
window.addEventListener('load', () => {
  renderAuthPanel();
  updateHeaderAuth();
  refreshLeaderboard();

  // Auto-refresh leaderboard every 30s
  lbRefreshTimer = setInterval(refreshLeaderboard, 30_000);

  // Watch for Pygbag progress events
  window.addEventListener('pygbag:progress', (e) => {
    const fill = document.querySelector('.progress-fill');
    if (fill) fill.style.width = `${e.detail}%`;
  });

  window.addEventListener('pygbag:ready', () => {
    const loading = document.querySelector('.game-loading');
    if (loading) loading.style.display = 'none';
  });
});
