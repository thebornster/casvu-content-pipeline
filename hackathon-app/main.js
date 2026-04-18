// =======================================
// CASVU — GEO-SEO Content Engine v2
// Real scraping + full content pipeline
// =======================================

let currentData = null;
let currentPlatform = 'instagram';
let currentEmailType = 'newsletter';

// --- URL helpers ---
window.setUrl = (url) => {
  document.getElementById('url-input').value = url;
  document.getElementById('url-input').focus();
};

// --- Main Generate ---
window.handleGenerate = async () => {
  const input = document.getElementById('url-input');
  const url = input.value.trim();
  if (!url) { showError('Please enter a website URL'); return; }

  const btn = document.getElementById('btn-generate');
  btn.classList.add('loading');
  hideError();
  document.getElementById('results-area').style.display = 'none';
  showLoading();

  try {
    // Step 1: Scrape
    await advanceStep(0, 'Fetching website content...');
    const scrapeRes = await fetch('/api/scrape', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    if (!scrapeRes.ok) {
      const err = await scrapeRes.json().catch(() => ({}));
      throw new Error(err.error || 'Failed to scrape website');
    }
    const scraped = await scrapeRes.json();

    // Step 2: Detect
    await advanceStep(1, 'Detecting industry & brand...');
    await sleep(400);

    // Step 3: Generate website copy
    await advanceStep(2, 'Generating GEO website copy...');
    const genRes = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scraped }),
    });
    if (!genRes.ok) throw new Error('Content generation failed');
    currentData = await genRes.json();

    // Step 4-6: Simulate remaining steps
    await advanceStep(3, 'Creating social media posts...');
    await sleep(300);
    await advanceStep(4, 'Building email campaigns...');
    await sleep(300);
    await advanceStep(5, 'Scoring AI citability...');
    await sleep(300);

    // Done
    hideLoading();
    btn.classList.remove('loading');
    renderResults();

  } catch (err) {
    hideLoading();
    btn.classList.remove('loading');
    showError(err.message);
  }
};

// --- Loading Animation ---
const stepLabels = [
  'Fetching website content',
  'Detecting industry & brand',
  'Generating GEO website copy',
  'Creating social media posts',
  'Building email campaigns',
  'Scoring AI citability',
];

function showLoading() {
  const overlay = document.getElementById('loading-overlay');
  overlay.style.display = 'flex';
  for (let i = 0; i < 6; i++) {
    const el = document.getElementById(`ls-${i + 1}`);
    el.className = 'loading-step';
    el.textContent = (i === 0 ? '● ' : '○ ') + stepLabels[i];
  }
  document.getElementById('ls-1').classList.add('active');
}

function hideLoading() {
  document.getElementById('loading-overlay').style.display = 'none';
}

async function advanceStep(index, text) {
  document.getElementById('loading-text').textContent = text;
  if (index > 0) {
    const prev = document.getElementById(`ls-${index}`);
    prev.classList.remove('active');
    prev.classList.add('done');
    prev.textContent = '✓ ' + stepLabels[index - 1];
  }
  const cur = document.getElementById(`ls-${index + 1}`);
  cur.classList.add('active');
  cur.textContent = '● ' + stepLabels[index];
  await sleep(200);
}

function showError(msg) {
  const bar = document.getElementById('error-bar');
  document.getElementById('error-text').textContent = msg;
  bar.style.display = 'flex';
}
function hideError() {
  document.getElementById('error-bar').style.display = 'none';
}

// --- Render All Results ---
function renderResults() {
  if (!currentData) return;
  document.getElementById('results-area').style.display = 'block';

  renderCompanyBar();
  animateScores();
  switchTab('website');
  renderWebsiteCopy();
  currentPlatform = 'instagram';
  renderSocialMedia();
  currentEmailType = 'newsletter';
  renderEmailContent();
  renderSEO();

  document.getElementById('score-dashboard').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// --- Company Bar ---
function renderCompanyBar() {
  const d = currentData;
  const industryEmojis = {
    bakery: '🍞', restaurant: '🍽️', pharmacy: '💊', tech: '🚀', ecommerce: '🛒',
    healthcare: '🏥', fitness: '💪', beauty: '💄', legal: '⚖️', realestate: '🏠',
    education: '📚', consulting: '📊', hotel: '🏨', automotive: '🚗', business: '🏢'
  };
  const emoji = industryEmojis[d.industry] || '🏢';

  document.getElementById('company-bar').innerHTML = `
    <div class="company-bar-icon">${emoji}</div>
    <div class="company-bar-info">
      <div class="company-bar-name">${d.companyName}</div>
      <div class="company-bar-meta">
        <span>${d.industry.charAt(0).toUpperCase() + d.industry.slice(1)}</span>
        <span>•</span>
        <span>${d.scrapedUrl}</span>
      </div>
    </div>
    <div class="company-bar-tag">${d.brandVoice}</div>
  `;
}

// --- Scores ---
function animateScores() {
  const s = currentData.scores;
  const circumference = 2 * Math.PI * 52;
  const offset = circumference - (s.total / 100) * circumference;
  document.getElementById('gauge-fill').style.strokeDashoffset = offset;
  animateCounter('gauge-value', 0, s.total, 1200);

  const mapping = [['abq', s.abq, 30], ['sc', s.sc, 25], ['sr', s.sr, 20], ['sd', s.sd, 15], ['us', s.us, 10]];
  mapping.forEach(([key, score, weight], i) => {
    setTimeout(() => {
      const weighted = Math.round(score * weight / 100);
      document.getElementById(`score-${key}`).textContent = `${weighted}/${weight}`;
      document.getElementById(`bar-${key}`).style.width = `${score}%`;
    }, 200 + i * 100);
  });
}

function animateCounter(id, start, end, duration) {
  const el = document.getElementById(id);
  const t0 = performance.now();
  function tick(now) {
    const p = Math.min((now - t0) / duration, 1);
    const e = 1 - Math.pow(1 - p, 3);
    el.textContent = Math.round(start + (end - start) * e);
    if (p < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

// --- Tabs ---
window.switchTab = (tab) => {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.getElementById(`panel-${tab}`).classList.add('active');
};

// --- Website Copy ---
function renderWebsiteCopy() {
  const wc = currentData.websiteCopy;
  let h = '';

  // Hero
  h += card('Hero Section', 'Generated', `
    <h2>${esc(wc.hero.headline)}</h2>
    <h3>${esc(wc.hero.subheadline)}</h3>
    <div class="cta-pill">${esc(wc.hero.cta)} →</div>
  `);

  // About
  const wc_words = wc.about.split(' ').length;
  h += card('About — GEO-Optimized Passage', `<span class="word-badge">${wc_words} words</span>`, `<p>${esc(wc.about)}</p>`);

  // Services
  wc.serviceBlocks.forEach(s => {
    h += card('Service Section', 'FAQ-Style', `<h2>${esc(s.heading)}</h2><p>${esc(s.body)}</p>`);
  });

  // FAQ
  if (wc.faq.length) {
    let faqHtml = '';
    wc.faq.forEach(f => { faqHtml += `<h3 style="margin-top:14px;color:var(--text-primary)">${esc(f.q)}</h3><p>${esc(f.a)}</p>`; });
    h += card('FAQ — AI Question-Targeting', 'GEO', faqHtml);
  }

  document.getElementById('panel-website').innerHTML = h;
}

// --- Social Media ---
window.switchPlatform = (platform) => {
  currentPlatform = platform;
  document.querySelectorAll('#panel-social .social-tab').forEach(b => b.classList.toggle('active', b.dataset.platform === platform));
  renderSocialMedia();
};

function renderSocialMedia() {
  const sm = currentData.socialMedia;
  const platform = currentPlatform;
  const data = sm[platform];
  if (!data) { document.getElementById('social-content').innerHTML = '<p style="color:var(--text-muted);padding:20px;">No content for this platform.</p>'; return; }

  let h = '';

  if (platform === 'instagram') {
    data.posts.forEach((p, i) => {
      h += socialPost('instagram', p.type, p.text, i);
    });
    if (data.reelIdeas?.length) {
      h += `<div style="margin-top:24px"><div style="font-size:.75rem;font-weight:700;color:var(--accent-amber);text-transform:uppercase;letter-spacing:.08em;margin-bottom:12px">📹 Reel Ideas</div><div class="ideas-grid">`;
      data.reelIdeas.forEach(r => { h += `<div class="idea-card"><p>${esc(r)}</p></div>`; });
      h += `</div></div>`;
    }
    if (data.storyIdeas?.length) {
      h += `<div style="margin-top:20px"><div style="font-size:.75rem;font-weight:700;color:var(--accent-rose);text-transform:uppercase;letter-spacing:.08em;margin-bottom:12px">📱 Story Ideas</div><div class="ideas-grid">`;
      data.storyIdeas.forEach(r => { h += `<div class="idea-card"><p>${esc(r)}</p></div>`; });
      h += `</div></div>`;
    }
  } else if (platform === 'tiktok') {
    data.scripts.forEach((s, i) => {
      h += `<div class="social-post"><div class="social-post-header"><span class="social-post-type tiktok">${esc(s.type)}</span>${copyButton(i, 'tiktok')}</div><div class="social-post-body">
        <p style="font-size:.8rem;color:var(--accent-amber);font-weight:600;margin-bottom:8px">🎬 Hook: "${esc(s.hook)}"</p>
        <pre>${esc(s.script)}</pre>
        <p style="font-size:.82rem;color:var(--text-secondary);margin-top:12px"><strong style="color:var(--text-primary)">Caption:</strong> ${esc(s.caption)}</p>
        <p style="font-size:.75rem;color:var(--text-muted);margin-top:6px">🎵 ${esc(s.sound)}</p>
      </div></div>`;
    });
  } else {
    const posts = data.posts || data.tweets || [];
    posts.forEach((p, i) => {
      h += socialPost(platform, p.type, p.text, i);
    });
  }

  document.getElementById('social-content').innerHTML = h;
}

function socialPost(platform, type, text, index) {
  return `<div class="social-post">
    <div class="social-post-header">
      <span class="social-post-type ${platform}">${esc(type)}</span>
      ${copyButton(index, platform)}
    </div>
    <div class="social-post-body"><pre>${esc(text)}</pre></div>
  </div>`;
}

function copyButton(index, platform) {
  return `<button class="copy-btn" onclick="copyPost(this, '${platform}', ${index})">📋 Copy</button>`;
}

window.copyPost = (btn, platform, index) => {
  const sm = currentData.socialMedia[platform];
  const posts = sm.posts || sm.tweets || sm.scripts || [];
  const post = posts[index];
  const text = post?.text || post?.caption || '';
  navigator.clipboard.writeText(text).then(() => {
    btn.textContent = '✓ Copied';
    btn.classList.add('copied');
    setTimeout(() => { btn.textContent = '📋 Copy'; btn.classList.remove('copied'); }, 2000);
  });
};

// --- Email ---
window.switchEmailType = (type) => {
  currentEmailType = type;
  document.querySelectorAll('#panel-email .social-tab').forEach(b => b.classList.toggle('active', b.dataset.platform === type));
  renderEmailContent();
};

function renderEmailContent() {
  const em = currentData.email[currentEmailType];
  if (!em) return;

  let bodyHtml = '';
  if (em.body.greeting) bodyHtml += `<p><strong>${esc(em.body.greeting)}</strong></p>`;
  if (em.body.intro) bodyHtml += `<p>${esc(em.body.intro)}</p>`;

  // Sections (newsletter)
  if (em.body.sections) {
    em.body.sections.forEach(sec => {
      bodyHtml += `<h3>${esc(sec.heading)}</h3><p>${esc(sec.content)}</p>`;
    });
  }
  // Offer (promo)
  if (em.body.offer) bodyHtml += `<p>${esc(em.body.offer)}</p>`;
  if (em.body.benefits) bodyHtml += `<pre style="font-family:var(--font-sans);font-size:.82rem;color:var(--accent-green);background:rgba(16,185,129,.08);padding:12px;border-radius:8px;white-space:pre-wrap">${esc(em.body.benefits)}</pre>`;
  if (em.body.urgency) bodyHtml += `<p style="font-weight:600;color:var(--accent-amber)">${esc(em.body.urgency)}</p>`;
  // Welcome
  if (em.body.whatToExpect) bodyHtml += `<p>${esc(em.body.whatToExpect)}</p>`;
  if (em.body.nextSteps) bodyHtml += `<p>${esc(em.body.nextSteps)}</p>`;

  // CTA
  if (em.body.cta) bodyHtml += `<a class="email-cta" href="${esc(em.body.cta.url)}" target="_blank">${esc(em.body.cta.text)}</a>`;
  // Footer
  if (em.body.footer) bodyHtml += `<div class="email-footer-text">${esc(em.body.footer)}</div>`;

  document.getElementById('email-content').innerHTML = `
    <div class="email-preview">
      <div class="email-header">
        <div class="email-field"><span class="email-field-label">Subject:</span><span class="email-field-value" style="font-weight:600;color:var(--text-primary)">${esc(em.subject)}</span></div>
        <div class="email-field"><span class="email-field-label">Preview:</span><span class="email-field-value">${esc(em.previewText)}</span></div>
      </div>
      <div class="email-body-content">${bodyHtml}</div>
    </div>
    <button class="copy-btn" style="margin-top:8px" onclick="copyEmail(this)">📋 Copy Full Email</button>
  `;
}

window.copyEmail = (btn) => {
  const em = currentData.email[currentEmailType];
  const text = `Subject: ${em.subject}\n\n${em.body.greeting || ''}\n\n${em.body.intro || ''}\n\n${em.body.sections?.map(s => s.heading + '\n' + s.content).join('\n\n') || em.body.offer || em.body.whatToExpect || ''}\n\n${em.body.cta?.text || ''}`;
  navigator.clipboard.writeText(text).then(() => {
    btn.textContent = '✓ Copied';
    btn.classList.add('copied');
    setTimeout(() => { btn.textContent = '📋 Copy Full Email'; btn.classList.remove('copied'); }, 2000);
  });
};

// --- SEO ---
function renderSEO() {
  const seo = currentData.seo;
  document.getElementById('panel-seo').innerHTML = `
    <div class="seo-panel">
      <div class="seo-title">SEO & GEO Metadata</div>
      <div class="seo-row"><span class="seo-row-label">Title</span><span class="seo-row-value">${esc(seo.title)}</span></div>
      <div class="seo-row"><span class="seo-row-label">Description</span><span class="seo-row-value">${esc(seo.description)}</span></div>
      <div class="seo-row"><span class="seo-row-label">Keywords</span><span class="seo-row-value">${seo.keywords.map(k => `<span class="seo-tag">${esc(k)}</span>`).join('')}</span></div>
    </div>
    <div class="seo-panel">
      <div class="seo-title">Schema.org JSON-LD</div>
      <div class="schema-block"><pre>${esc(JSON.stringify(seo.schema, null, 2))}</pre></div>
      <button class="copy-btn" style="margin-top:12px" onclick="copySchema(this)">📋 Copy Schema</button>
    </div>
  `;
}

window.copySchema = (btn) => {
  navigator.clipboard.writeText(JSON.stringify(currentData.seo.schema, null, 2)).then(() => {
    btn.textContent = '✓ Copied';
    btn.classList.add('copied');
    setTimeout(() => { btn.textContent = '📋 Copy Schema'; btn.classList.remove('copied'); }, 2000);
  });
};

// --- Helpers ---
function card(label, typeHtml, bodyHtml) {
  return `<div class="content-card"><div class="content-card-header"><span class="content-card-label">${label}</span><span class="content-card-type">${typeHtml}</span></div><div class="content-card-body">${bodyHtml}</div></div>`;
}

function esc(s) {
  if (!s) return '';
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// --- Enter key ---
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('url-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') handleGenerate();
  });
});
