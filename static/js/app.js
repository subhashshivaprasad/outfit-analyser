/* ─── State ─────────────────────────────────────────────────── */
let selectedFile = null;
let analysisResult = null;

/* ─── DOM References ─────────────────────────────────────────── */
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const previewContainer = document.getElementById('preview-container');
const previewImg = document.getElementById('preview-img');
const analyseBtn = document.getElementById('analyse-btn');
const uploadContent = document.getElementById('upload-content');
const loadingOverlay = document.getElementById('loading-overlay');
const resultsSection = document.getElementById('results-section');
const demoBanner = document.getElementById('demo-banner');

/* ─── Upload Zone Events ─────────────────────────────────────── */
uploadZone.addEventListener('click', (e) => {
    if (e.target.closest('.change-btn')) return;
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) handleFile(file);
});

uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
});

uploadZone.addEventListener('dragleave', () => {
    uploadZone.classList.remove('drag-over');
});

uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) handleFile(file);
    else showToast('Please drop an image file (JPEG, PNG, WebP)', 'error');
});

document.querySelector('.change-btn')?.addEventListener('click', (e) => {
    e.stopPropagation();
    fileInput.click();
});

/* ─── File Handling ──────────────────────────────────────────── */
function handleFile(file) {
    selectedFile = file;

    const reader = new FileReader();
    reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewContainer.classList.add('visible');
        uploadContent.style.display = 'none';
        uploadZone.classList.add('has-image');
        analyseBtn.classList.add('visible');
        // Reset previous results
        resultsSection.classList.remove('visible');
        analysisResult = null;
    };
    reader.readAsDataURL(file);
}

/* ─── Analysis Flow ──────────────────────────────────────────── */
analyseBtn.addEventListener('click', runAnalysis);

async function runAnalysis() {
    if (!selectedFile) return;

    // Show loading
    setLoadingState(true);
    resultsSection.classList.remove('visible');
    demoBanner.classList.remove('visible');

    setLoadingStep(0); // Scanning
    await sleep(600);

    try {
        // Step 1: Analyse outfit
        const formData = new FormData();
        formData.append('file', selectedFile);
        setLoadingStep(1);

        const analysisRes = await fetch('/api/analyze', { method: 'POST', body: formData });
        if (!analysisRes.ok) {
            const err = await analysisRes.json();
            throw new Error(err.detail || 'Analysis failed');
        }
        analysisResult = await analysisRes.json();

        setLoadingStep(2); // Generating outfit
        await sleep(400);

        // Step 2: Generate outfit image
        const genRes = await fetch('/api/generate-image', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: analysisResult.suggested_outfit_prompt })
        });

        let genData = null;
        if (genRes.ok) {
            genData = await genRes.json();
        }

        setLoadingStep(3); // Preparing results
        await sleep(400);

        // Render results
        renderResults(analysisResult, genData);

        // Show demo banner if in demo mode
        if (analysisResult.demo_mode) {
            demoBanner.classList.add('visible');
        }

        setLoadingState(false);
        resultsSection.classList.add('visible');
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

    } catch (err) {
        setLoadingState(false);
        showToast(err.message || 'Something went wrong. Please try again.', 'error');
        console.error(err);
    }
}

/* ─── Render Results ─────────────────────────────────────────── */
function renderResults(data, genData) {
    // Match badge
    const badge = document.getElementById('match-badge');
    badge.className = `match-badge ${data.is_match ? 'is-match' : 'no-match'}`;
    badge.innerHTML = data.is_match
        ? '✅ &nbsp;It\'s a Match!'
        : '❌ &nbsp;Not a Match';

    // Style category
    document.getElementById('style-category').textContent = data.style_category || '';

    // Score ring animation
    animateScoreRing(data.match_score);

    // Detected items
    const tagsContainer = document.getElementById('item-tags');
    tagsContainer.innerHTML = (data.detected_items || [])
        .map(item => `<span class="item-tag">${escHtml(item)}</span>`)
        .join('');

    // Color palette
    const swatchContainer = document.getElementById('color-swatches');
    swatchContainer.innerHTML = (data.color_palette || [])
        .map(color => {
            const css = colorNameToCSS(color);
            return `<div class="color-swatch" style="background:${css}" title="${escHtml(color)}"></div>
              <span class="color-name">${escHtml(color)}</span>`;
        })
        .join('<span style="opacity:.2;margin:0 .2rem">|</span>');

    // Style analysis
    document.getElementById('style-analysis').textContent = data.style_analysis || '';

    // Issues
    const issuesList = document.getElementById('issues-list');
    if (data.issues && data.issues.length && !data.is_match) {
        issuesList.innerHTML = data.issues
            .map(issue => `
        <li>
          <span class="issue-dot">!</span>
          <span>${escHtml(issue)}</span>
        </li>`)
            .join('');
        document.getElementById('issues-card').style.display = '';
    } else {
        document.getElementById('issues-card').style.display = 'none';
    }

    // Suggestions
    const suggBox = document.getElementById('suggestions-box');
    if (data.is_match) {
        document.getElementById('suggestions-card').style.display = 'none';
    } else {
        document.getElementById('suggestions-card').style.display = '';
        document.getElementById('suggestion-text').textContent = data.suggestions || '';
    }

    // Your photo comparison
    document.getElementById('original-img').src = previewImg.src;

    // Generated image
    const genImgEl = document.getElementById('generated-img');
    const genLoading = document.getElementById('gen-loading');
    const genSource = document.getElementById('gen-source');

    if (genData && genData.image_b64) {
        genImgEl.src = `data:image/png;base64,${genData.image_b64}`;
        genImgEl.style.display = 'block';
        genLoading.style.display = 'none';

        const sourceLabels = {
            nano_banana: '🍌 Nano Banana',
            gemini: '✨ Gemini AI',
            demo: '🎨 Demo Preview'
        };
        genSource.textContent = sourceLabels[genData.source] || 'AI Generated';
    } else {
        genImgEl.style.display = 'none';
        genLoading.style.display = 'flex';
        genLoading.innerHTML = '<span style="font-size:1.5rem">🎨</span><span>Image unavailable — add API keys to generate outfits</span>';
    }

    // Show/hide generated section based on match
    const genSection = document.getElementById('generated-section');
    genSection.style.display = data.is_match ? 'none' : '';
}

/* ─── Score Ring Animation ───────────────────────────────────── */
function animateScoreRing(score) {
    const fill = document.getElementById('score-fill');
    const scoreEl = document.getElementById('score-value');
    const CIRCUMFERENCE = 314;

    // Set gradient class
    fill.className = 'score-ring-fill ' + (score >= 70 ? 'high' : score >= 45 ? 'medium' : 'low');

    // Animate number
    let current = 0;
    const duration = 1200;
    const start = performance.now();
    function tick(now) {
        const elapsed = now - start;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        current = Math.round(eased * score);
        scoreEl.textContent = current;
        const offset = CIRCUMFERENCE - (eased * score / 100) * CIRCUMFERENCE;
        fill.style.strokeDashoffset = offset;
        if (progress < 1) requestAnimationFrame(tick);
    }
    // Reset then animate
    fill.style.strokeDashoffset = CIRCUMFERENCE;
    requestAnimationFrame(tick);
}

/* ─── Loading State Helpers ──────────────────────────────────── */
function setLoadingState(active) {
    loadingOverlay.classList.toggle('visible', active);
    analyseBtn.disabled = active;
    if (!active) {
        // Reset steps
        document.querySelectorAll('.loading-step').forEach(s => {
            s.classList.remove('active', 'done');
        });
    }
}

function setLoadingStep(index) {
    const steps = document.querySelectorAll('.loading-step');
    steps.forEach((step, i) => {
        step.classList.remove('active', 'done');
        if (i < index) step.classList.add('done');
        if (i === index) step.classList.add('active');
    });
}

/* ─── Toast Notification ─────────────────────────────────────── */
function showToast(msg, type = 'info') {
    const toast = document.createElement('div');
    toast.style.cssText = `
    position:fixed; bottom:2rem; left:50%; transform:translateX(-50%);
    background: ${type === 'error' ? 'rgba(248,113,113,.15)' : 'rgba(52,211,153,.1)'};
    border: 1px solid ${type === 'error' ? 'rgba(248,113,113,.4)' : 'rgba(52,211,153,.3)'};
    color: ${type === 'error' ? '#f87171' : '#34d399'};
    padding: .75rem 1.5rem; border-radius: 99px;
    font-size: .88rem; font-weight: 500;
    backdrop-filter: blur(12px);
    z-index: 9999; white-space: nowrap;
    animation: toastIn .3s ease;
  `;
    toast.textContent = msg;

    const style = document.createElement('style');
    style.textContent = `@keyframes toastIn{from{opacity:0;transform:translateX(-50%) translateY(10px)}to{opacity:1;transform:translateX(-50%) translateY(0)}}`;
    document.head.appendChild(style);
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
}

/* ─── Utility ────────────────────────────────────────────────── */
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function colorNameToCSS(name) {
    // Map common color names to CSS-friendly values
    const map = {
        'red': '#ef4444', 'blue': '#3b82f6', 'green': '#22c55e',
        'yellow': '#eab308', 'orange': '#f97316', 'purple': '#a855f7',
        'pink': '#ec4899', 'white': '#f8fafc', 'black': '#1e1b4b',
        'grey': '#6b7280', 'gray': '#6b7280', 'brown': '#92400e',
        'navy': '#1e3a5f', 'beige': '#d4c5a9', 'cream': '#fefce8',
        'teal': '#14b8a6', 'cyan': '#06b6d4', 'gold': '#f59e0b',
        'silver': '#9ca3af', 'khaki': '#a3a35d', 'olive': '#4a5019',
        'charcoal': '#374151', 'burgundy': '#881337', 'maroon': '#7f1d1d',
        'lavender': '#c4b5fd', 'mint': '#86efac', 'coral': '#f97316',
        'indigo': '#6366f1', 'violet': '#8b5cf6',
    };
    const lower = name.toLowerCase().trim();
    return map[lower] || (lower.startsWith('#') ? lower : `hsl(${Math.random() * 360},50%,60%)`);
}

/* ─── Health Check on Load ───────────────────────────────────── */
async function checkHealth() {
    try {
        const res = await fetch('/health');
        if (res.ok) {
            const data = await res.json();
            console.log('API Status:', data);
        }
    } catch (_) { /* silent */ }
}

checkHealth();
