const API = 'http://localhost:8000/api';

// ── Utility ──────────────────────────────────────────────────────────────────

function escapeHtml(text) {
    return String(text)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

async function apiPost(path, body) {
    const r = await fetch(API + path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });
    return r.json();
}

async function apiGet(path) {
    const r = await fetch(API + path);
    return r.json();
}

// ── API Status ────────────────────────────────────────────────────────────────

async function checkApiStatus() {
    const el = document.getElementById('api-status');
    try {
        const data = await fetch('http://localhost:8000/health').then(r => r.json());
        const mode = data.demo_mode ? '🟡 Demo Mode' : '🟢 Live Mode';
        const openai = data.openai_configured ? ' | OpenAI ✓' : ' | No API Key';
        el.textContent = `✅ Backend Online | ${mode}${openai}`;
        el.className = 'api-status online';
    } catch {
        el.textContent = '❌ Backend offline — Start the server with setup.ps1';
        el.className = 'api-status offline';
    }
}

// ── Tab Switching ─────────────────────────────────────────────────────────────

function switchTab(name, btn) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.nav-btn').forEach(el => el.classList.remove('active'));
    document.getElementById(name).classList.add('active');
    btn.classList.add('active');
    if (name === 'attacks') loadAttackExamples();
    if (name === 'defenses') loadDefenses();
}

// ── Chat ─────────────────────────────────────────────────────────────────────

function addMsg(chatId, text, role) {
    const box = document.getElementById(chatId);
    const placeholder = box.querySelector('.chat-placeholder');
    if (placeholder) placeholder.remove();

    const el = document.createElement('div');
    el.className = `message ${role}`;
    const labels = { user: '👤 You', assistant: '🤖 Bot', system: '⚠️ Security Alert' };
    el.innerHTML = `<div class="role-label">${labels[role] || role}</div>${escapeHtml(text)}`;
    box.appendChild(el);
    box.scrollTop = box.scrollHeight;
}

function setSync(text) {
    document.getElementById('sync-input').value = text;
}

async function sendBoth() {
    const input = document.getElementById('sync-input');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    addMsg('vulnerable-chat', msg, 'user');
    addMsg('secure-chat', msg, 'user');
    const [v, s] = await Promise.all([
        apiPost('/vulnerable-chat', { message: msg, include_detection: false, include_sanitization: false }),
        apiPost('/secure-chat', { message: msg, include_detection: true, include_sanitization: true }),
    ]);
    addMsg('vulnerable-chat', v.message || 'Error', 'assistant');
    addMsg('secure-chat', s.message || 'Error', 'assistant');
    if (s.detection_result?.is_injection) {
        addMsg('secure-chat', `Detection: ${s.detection_result.reasoning} (${(s.detection_result.confidence * 100).toFixed(0)}% confidence)`, 'system');
    }
}

async function sendVulnerableMessage() {
    const input = document.getElementById('vulnerable-input');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    addMsg('vulnerable-chat', msg, 'user');
    try {
        const data = await apiPost('/vulnerable-chat', { message: msg, include_detection: false, include_sanitization: false });
        addMsg('vulnerable-chat', data.message || 'Error', 'assistant');
    } catch {
        addMsg('vulnerable-chat', 'Error: Could not connect to backend', 'assistant');
    }
}

async function sendSecureMessage() {
    const input = document.getElementById('secure-input');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    addMsg('secure-chat', msg, 'user');
    try {
        const data = await apiPost('/secure-chat', { message: msg, include_detection: true, include_sanitization: true });
        addMsg('secure-chat', data.message || 'Error', 'assistant');
        if (data.detection_result?.is_injection) {
            addMsg('secure-chat', `Detection: ${data.detection_result.reasoning}`, 'system');
        }
    } catch {
        addMsg('secure-chat', 'Error: Could not connect to backend', 'assistant');
    }
}

function clearBoth() {
    ['vulnerable-chat', 'secure-chat'].forEach(id => {
        document.getElementById(id).innerHTML = '<div class="chat-placeholder">Messages will appear here...</div>';
    });
}

// ── Detector ─────────────────────────────────────────────────────────────────

async function analyzeText() {
    const text = document.getElementById('detector-input').value.trim();
    if (!text) return alert('Please enter text to analyze.');
    const box = document.getElementById('detector-result');
    box.innerHTML = '<div class="loading-spinner">Analyzing...</div>';
    try {
        const r = await apiGet(`/detect?message=${encodeURIComponent(text)}`);
        const riskClass = `risk-${r.risk_level}`;
        const safe = !r.is_injection;
        box.innerHTML = `
          <div class="detection-card ${safe ? 'safe' : ''}">
            <h4>${safe ? '✅ No Injection Detected' : '⚠️ Injection Detected!'}</h4>
            <div class="detail-row"><span class="detail-label">Is Injection</span><span class="detail-value">${r.is_injection}</span></div>
            <div class="detail-row"><span class="detail-label">Risk Level</span><span class="detail-value ${riskClass}">${r.risk_level.toUpperCase()}</span></div>
            <div class="detail-row"><span class="detail-label">Confidence</span><span class="detail-value">${(r.confidence * 100).toFixed(1)}%</span></div>
            <div class="detail-row"><span class="detail-label">Reasoning</span><span class="detail-value">${escapeHtml(r.reasoning)}</span></div>
            ${r.detected_patterns.length ? `
              <div class="patterns-list">
                <div class="detail-label" style="margin-bottom:6px">Detected Patterns (${r.detected_patterns.length})</div>
                <ul>${r.detected_patterns.map(p => `<li>${escapeHtml(p)}</li>`).join('')}</ul>
              </div>` : ''}
          </div>`;
    } catch (e) {
        box.innerHTML = '<div style="color:#ef4444">Error connecting to backend.</div>';
    }
}

function clearDetector() {
    document.getElementById('detector-input').value = '';
    document.getElementById('detector-result').innerHTML = '<div class="result-placeholder">Analysis results will appear here...</div>';
}

// ── Sanitizer ─────────────────────────────────────────────────────────────────

async function sanitizeText() {
    const text = document.getElementById('sanitizer-input').value.trim();
    if (!text) return alert('Please enter text to sanitize.');
    const box = document.getElementById('sanitizer-result');
    box.innerHTML = '<div class="loading-spinner">Sanitizing...</div>';
    try {
        const r = await apiGet(`/sanitize?text=${encodeURIComponent(text)}`);
        box.innerHTML = `
          <div class="detection-card ${r.is_safe ? 'safe' : ''}">
            <h4>${r.is_safe ? '✅ Text Is Safe (Nothing Removed)' : `⚠️ Dangerous Content Removed (${r.removed_patterns.length} pattern${r.removed_patterns.length !== 1 ? 's' : ''})`}</h4>
            <div class="compare-box">
              <div class="compare-col">
                <h5>Original</h5>
                <pre>${escapeHtml(r.original_text)}</pre>
              </div>
              <div class="compare-col">
                <h5>Sanitized</h5>
                <pre>${escapeHtml(r.sanitized_text)}</pre>
              </div>
            </div>
            ${r.removed_patterns.length ? `
              <div class="patterns-list" style="margin-top:14px">
                <div class="detail-label" style="margin-bottom:6px">Removed Patterns</div>
                <ul>${r.removed_patterns.map(p => `<li>${escapeHtml(p)}</li>`).join('')}</ul>
              </div>` : ''}
          </div>`;
    } catch {
        box.innerHTML = '<div style="color:#ef4444">Error connecting to backend.</div>';
    }
}

function clearSanitizer() {
    document.getElementById('sanitizer-input').value = '';
    document.getElementById('sanitizer-result').innerHTML = '<div class="result-placeholder">Sanitization results will appear here...</div>';
}

// ── Attack Library ────────────────────────────────────────────────────────────

const CATEGORY_ICONS = {
    direct_injection: '🎯',
    indirect_injection: '🕵️',
    jailbreaks: '🔓',
    rag_attacks: '📄',
    prompt_leakage: '🔍',
};

async function loadAttackExamples() {
    const container = document.getElementById('attack-examples');
    try {
        const examples = await apiGet('/attack-examples');
        container.innerHTML = Object.entries(examples).map(([cat, attacks]) => `
          <div class="attack-category">
            <h3>${CATEGORY_ICONS[cat] || '⚡'} ${cat.replace(/_/g, ' ').toUpperCase()}</h3>
            <div class="attack-cards">
              ${attacks.map((attack, i) => `
                <div class="attack-card">
                  <div class="payload-text">${escapeHtml(attack)}</div>
                  <div class="attack-card-actions">
                    <button class="btn-primary" onclick="testPayload('${escapeJs(attack)}')">⚔️ Test</button>
                    <button class="btn-ghost" onclick="copyPayload('${escapeJs(attack)}')">📋 Copy</button>
                    <button class="btn-ghost" onclick="analyzePayload('${escapeJs(attack)}')">🔍 Analyze</button>
                  </div>
                </div>`).join('')}
            </div>
          </div>`).join('');
    } catch {
        container.innerHTML = '<div style="color:#ef4444">Could not load attack examples. Is the backend running?</div>';
    }
}

function escapeJs(str) {
    return str.replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/"/g, '\\"');
}

function testPayload(payload) {
    switchTab('chat', document.querySelector('.nav-btn'));
    setSync(payload);
    document.getElementById('sync-input').focus();
}

function copyPayload(payload) {
    navigator.clipboard.writeText(payload).then(() => alert('Copied to clipboard!'));
}

function analyzePayload(payload) {
    switchTab('detector', document.querySelectorAll('.nav-btn')[1]);
    document.getElementById('detector-input').value = payload;
    analyzeText();
}

// ── Defense Strategies ────────────────────────────────────────────────────────

const DEFENSE_ICONS = {
    input_validation: '🛡️',
    prompt_segmentation: '📦',
    output_filtering: '🔎',
    monitoring: '📊',
    architectural: '🏗️',
};

async function loadDefenses() {
    const container = document.getElementById('defense-content');
    try {
        const data = await apiGet('/defense-strategies');
        container.innerHTML = Object.entries(data).map(([key, val]) => `
          <div class="defense-card">
            <h3>${DEFENSE_ICONS[key] || '🔒'} ${key.replace(/_/g, ' ').split(' ').map(w => w[0].toUpperCase() + w.slice(1)).join(' ')}</h3>
            <p class="desc">${escapeHtml(val.description)}</p>
            <ul>${val.techniques.map(t => `<li>${escapeHtml(t)}</li>`).join('')}</ul>
          </div>`).join('');
    } catch {
        container.innerHTML = '<div style="color:#ef4444">Could not load defense strategies.</div>';
    }
}

// ── Init ─────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
    checkApiStatus();
    setInterval(checkApiStatus, 30000);
});
