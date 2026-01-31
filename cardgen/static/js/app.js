// ---- Theme toggle ----
const btnTheme = document.getElementById('btn-theme');
const root = document.documentElement;
const saved = sessionStorage.getItem('theme');
if (saved) root.setAttribute('data-theme', saved);
function updateIcon() {
    btnTheme.textContent = root.getAttribute('data-theme') === 'light' ? '\u2600' : '\u263E';
}
updateIcon();
btnTheme.addEventListener('click', () => {
    const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
    root.setAttribute('data-theme', next);
    sessionStorage.setItem('theme', next);
    updateIcon();
});

// ---- Elements ----
const btnOpen = document.getElementById('btn-open-project');
const projectPath = document.getElementById('project-path');
const templateSelect = document.getElementById('template-select');
const dataSelect = document.getElementById('data-select');
const btnGenerate = document.getElementById('btn-generate');
const templateList = document.getElementById('template-list');
const deckList = document.getElementById('deck-list');
const btnExportPdf = document.getElementById('btn-export-pdf');
const btnExportBacksPdf = document.getElementById('btn-export-backs-pdf');
const btnExportBackPng = document.getElementById('btn-export-back-png');
const backTemplateSelect = document.getElementById('back-template-select');
const previewArea = document.getElementById('preview-area');
const previewNav = document.getElementById('preview-nav');
const btnPrev = document.getElementById('btn-prev');
const btnNext = document.getElementById('btn-next');
const navCounter = document.getElementById('nav-counter');
let _currentDeckIndex = -1;

// ---- Open Project ----
btnOpen.addEventListener('click', async () => {
    const res = await fetch('/api/pick-directory', { method: 'POST' });
    const data = await res.json();
    if (!data.path) return;
    projectPath.textContent = data.path;
    sessionStorage.setItem('projectPath', data.path);
    sessionStorage.removeItem('selectedTemplate');
    sessionStorage.removeItem('selectedData');
    loadTemplates();
    loadDataFiles();
});

// ---- Load templates into both selects ----
async function loadTemplates() {
    const res = await fetch('/api/templates');
    const data = await res.json();
    if (!res.ok) return;
    templateSelect.disabled = false;
    templateSelect.innerHTML = '<option value="">-- select template --</option>';
    backTemplateSelect.innerHTML = '<option value="">-- no back --</option>';
    backTemplateSelect.disabled = false;
    data.templates.forEach(name => {
        const opt = document.createElement('option');
        opt.value = name;
        opt.textContent = name;
        templateSelect.appendChild(opt);
        const bopt = document.createElement('option');
        bopt.value = name;
        bopt.textContent = name;
        backTemplateSelect.appendChild(bopt);
    });
}

// ---- Load data files into select ----
async function loadDataFiles() {
    const res = await fetch('/api/data-files');
    const data = await res.json();
    if (!res.ok) return;
    dataSelect.disabled = false;
    dataSelect.innerHTML = '<option value="">-- select data file --</option>';
    data.files.forEach(name => {
        const opt = document.createElement('option');
        opt.value = name;
        opt.textContent = name;
        dataSelect.appendChild(opt);
    });
}

dataSelect.addEventListener('change', () => {
    const name = dataSelect.value;
    if (name) sessionStorage.setItem('selectedData', name);
    else sessionStorage.removeItem('selectedData');
    updateGenerateButton();
});

function updateGenerateButton() {
    btnGenerate.disabled = !(templateSelect.value && dataSelect.value);
}

// ---- Current deck data (for back info) ----
let _deckCards = [];

// ---- Generate Deck ----
btnGenerate.addEventListener('click', async () => {
    const template = templateSelect.value;
    const dataFile = dataSelect.value;
    if (!template || !dataFile) return;

    btnGenerate.disabled = true;
    btnGenerate.textContent = 'Generating...';

    const res = await fetch('/api/generate-deck', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ template, data_file: dataFile }),
    });
    const data = await res.json();

    btnGenerate.textContent = 'Generate Deck';
    updateGenerateButton();

    if (!res.ok) return;

    _deckCards = data.cards;
    deckList.innerHTML = '';
    data.cards.forEach(card => {
        const li = document.createElement('li');
        li.textContent = card.label;
        li.addEventListener('click', () => {
            deckList.querySelectorAll('li').forEach(el => el.classList.remove('active'));
            templateList.querySelectorAll('li').forEach(el => el.classList.remove('active'));
            li.classList.add('active');
            showCardPreview(template, card.index);
        });
        deckList.appendChild(li);
    });
    btnExportPdf.disabled = false;
    btnExportBacksPdf.disabled = false;
    document.getElementById('btn-export-tts').disabled = false;
});

// ---- Atlas params helper ----
function atlasQuery() {
    const cols = document.getElementById('atlas-cols').value;
    const rows = document.getElementById('atlas-rows').value;
    const gap = document.getElementById('atlas-gap').value;
    return `cols=${cols}&rows=${rows}&gap=${gap}`;
}

// ---- Export PDF ----
btnExportPdf.addEventListener('click', () => {
    window.open('/api/export-pdf?' + atlasQuery(), '_blank');
});

// ---- Export TTS (save atlas as PNG) ----
document.getElementById('btn-export-tts').addEventListener('click', () => {
    window.open('/api/atlas?' + atlasQuery() + '&save=1', '_blank');
});

// ---- Export Backs PDF ----
btnExportBacksPdf.addEventListener('click', () => {
    const backTpl = backTemplateSelect.value;
    window.open('/api/export-pdf?' + atlasQuery() + '&backs=1&back_tpl=' + encodeURIComponent(backTpl || ''), '_blank');
});

// ---- Back template change → refresh preview + toggle button ----
backTemplateSelect.addEventListener('change', () => {
    btnExportBackPng.disabled = !backTemplateSelect.value;
    // If a template is shown (no deck card active), re-render template preview
    const activeTpl = templateList.querySelector('li.active');
    if (activeTpl) {
        showTemplatePreview(templateSelect.value);
        return;
    }
    // If a deck card is active, re-render card preview
    const activeDeck = deckList.querySelector('li.active');
    if (activeDeck) {
        const idx = Array.from(deckList.children).indexOf(activeDeck);
        if (idx >= 0) showCardPreview(templateSelect.value, idx);
    }
});

// ---- Export single back as PNG ----
btnExportBackPng.addEventListener('click', () => {
    const backTpl = backTemplateSelect.value;
    if (!backTpl) return;
    window.open('/api/export-card-png/' + encodeURIComponent(backTpl), '_blank');
});

// ---- Deck navigation ----
function updateNav() {
    if (_deckCards.length === 0 || _currentDeckIndex < 0) {
        previewNav.style.display = 'none';
        return;
    }
    previewNav.style.display = 'flex';
    navCounter.textContent = (_currentDeckIndex + 1) + ' / ' + _deckCards.length;
    btnPrev.disabled = _currentDeckIndex <= 0;
    btnNext.disabled = _currentDeckIndex >= _deckCards.length - 1;
}

function navigateDeck(delta) {
    const newIndex = _currentDeckIndex + delta;
    if (newIndex < 0 || newIndex >= _deckCards.length) return;
    _currentDeckIndex = newIndex;
    const template = templateSelect.value;
    showCardPreview(template, newIndex);
    // Sync sidebar selection
    const items = deckList.querySelectorAll('li');
    items.forEach(el => el.classList.remove('active'));
    if (items[newIndex]) items[newIndex].classList.add('active');
    templateList.querySelectorAll('li').forEach(el => el.classList.remove('active'));
}

btnPrev.addEventListener('click', () => navigateDeck(-1));
btnNext.addEventListener('click', () => navigateDeck(1));

// ---- Card Preview (front + back side by side) ----
async function showCardPreview(template, index) {
    _currentDeckIndex = index;
    previewArea.innerHTML = '';
    const res = await fetch('/api/template-config/' + encodeURIComponent(template));
    const cfg = res.ok ? await res.json() : { width_px: 238, height_px: 333 };
    const w = cfg.width_px;
    const h = cfg.height_px;

    // Determine back template: Excel "back" column > selector
    const card = _deckCards.find(c => c.index === index);
    const backTpl = (card && card.back) || backTemplateSelect.value;

    const container = document.createElement('div');
    container.className = 'preview-pair';

    // Front card
    const frontWrapper = document.createElement('div');
    frontWrapper.className = 'preview-wrapper';
    const frontIframe = document.createElement('iframe');
    frontIframe.className = 'preview-iframe';
    frontIframe.width = w;
    frontIframe.height = h;
    frontIframe.scrolling = 'no';
    frontIframe.src = '/api/card-preview/' + encodeURIComponent(template) + '/' + index;
    frontWrapper.appendChild(frontIframe);
    container.appendChild(frontWrapper);

    // Back card (if back template selected)
    let backWrapper = null;
    let backIframe = null;
    if (backTpl) {
        backWrapper = document.createElement('div');
        backWrapper.className = 'preview-wrapper';
        backIframe = document.createElement('iframe');
        backIframe.className = 'preview-iframe';
        backIframe.width = w;
        backIframe.height = h;
        backIframe.scrolling = 'no';
        backIframe.src = '/api/card-preview/' + encodeURIComponent(backTpl) + '/' + index;
        backWrapper.appendChild(backIframe);
        container.appendChild(backWrapper);
    }

    previewArea.appendChild(container);

    function fitPreview() {
        const pad = 48;
        const areaW = previewArea.clientWidth - pad;
        const areaH = previewArea.clientHeight - pad;
        const totalW = backTpl ? w * 2 + 24 : w; // 24px gap between cards
        const scale = Math.min(1, areaW / totalW, areaH / h);
        frontWrapper.style.width = w + 'px';
        frontWrapper.style.height = h + 'px';
        if (backWrapper) {
            backWrapper.style.width = w + 'px';
            backWrapper.style.height = h + 'px';
        }
        container.style.transform = 'scale(' + scale + ')';
    }

    frontIframe.addEventListener('load', fitPreview);
    if (backIframe) backIframe.addEventListener('load', fitPreview);
    window.addEventListener('resize', fitPreview);
    fitPreview();
    stopWatching();
    updateNav();
}

// ---- Template select → update right sidebar ----
templateSelect.addEventListener('change', () => {
    const name = templateSelect.value;
    if (name) sessionStorage.setItem('selectedTemplate', name);
    else sessionStorage.removeItem('selectedTemplate');
    updateGenerateButton();
    btnExportPdf.disabled = true;
    btnExportBacksPdf.disabled = true;
    document.getElementById('btn-export-tts').disabled = true;
    deckList.innerHTML = '<li class="cardlist-empty">No deck generated</li>';
    if (!name) {
        templateList.innerHTML = '<li class="cardlist-empty">No template selected</li>';
        showPlaceholder();
        return;
    }
    templateList.innerHTML = '';
    const li = document.createElement('li');
    li.textContent = name;
    li.addEventListener('click', () => {
        templateList.querySelectorAll('li').forEach(el => el.classList.remove('active'));
        li.classList.add('active');
        showTemplatePreview(name);
    });
    templateList.appendChild(li);
    // Auto-click to preview
    li.click();
});

// ---- Preview ----
async function showTemplatePreview(name) {
    _currentDeckIndex = -1;
    updateNav();
    previewArea.innerHTML = '';
    const res = await fetch('/api/template-config/' + encodeURIComponent(name));
    const cfg = res.ok ? await res.json() : { width_px: 238, height_px: 333 };
    const w = cfg.width_px;
    const h = cfg.height_px;

    const backTpl = backTemplateSelect.value;

    const container = document.createElement('div');
    container.className = 'preview-pair';

    // Front
    const frontWrapper = document.createElement('div');
    frontWrapper.className = 'preview-wrapper';
    const frontIframe = document.createElement('iframe');
    frontIframe.className = 'preview-iframe';
    frontIframe.width = w;
    frontIframe.height = h;
    frontIframe.scrolling = 'no';
    frontIframe.src = '/api/template-preview/' + encodeURIComponent(name);
    frontWrapper.appendChild(frontIframe);
    container.appendChild(frontWrapper);

    // Back (if selector has value)
    let backWrapper = null;
    let backIframe = null;
    if (backTpl) {
        backWrapper = document.createElement('div');
        backWrapper.className = 'preview-wrapper';
        backIframe = document.createElement('iframe');
        backIframe.className = 'preview-iframe';
        backIframe.width = w;
        backIframe.height = h;
        backIframe.scrolling = 'no';
        backIframe.src = '/api/template-preview/' + encodeURIComponent(backTpl);
        backWrapper.appendChild(backIframe);
        container.appendChild(backWrapper);
    }

    previewArea.appendChild(container);

    function fitPreview() {
        const pad = 48;
        const areaW = previewArea.clientWidth - pad;
        const areaH = previewArea.clientHeight - pad;
        const totalW = backTpl ? w * 2 + 24 : w;
        const scale = Math.min(1, areaW / totalW, areaH / h);
        frontWrapper.style.width = w + 'px';
        frontWrapper.style.height = h + 'px';
        if (backWrapper) {
            backWrapper.style.width = w + 'px';
            backWrapper.style.height = h + 'px';
        }
        container.style.transform = 'scale(' + scale + ')';
    }

    frontIframe.addEventListener('load', fitPreview);
    if (backIframe) backIframe.addEventListener('load', fitPreview);
    window.addEventListener('resize', fitPreview);
    fitPreview();
    startWatching(name);
}

// ---- File watcher (polling mtime) ----
let _watchInterval = null;
let _lastMtime = 0;

function startWatching(name) {
    stopWatching();
    _lastMtime = 0;
    _watchInterval = setInterval(async () => {
        const res = await fetch('/api/template-mtime/' + encodeURIComponent(name));
        if (!res.ok) return;
        const data = await res.json();
        if (_lastMtime && data.mtime > _lastMtime) {
            const iframe = previewArea.querySelector('.preview-iframe');
            if (iframe) {
                iframe.contentWindow.location.reload();
            }
        }
        _lastMtime = data.mtime;
    }, 1000);
}

function stopWatching() {
    if (_watchInterval) {
        clearInterval(_watchInterval);
        _watchInterval = null;
    }
}

function showPlaceholder() {
    _currentDeckIndex = -1;
    updateNav();
    stopWatching();
    previewArea.innerHTML = `
        <div class="preview-placeholder">
            <div class="placeholder-icon">&#128196;</div>
            <div class="placeholder-text">Select a card from the list to preview</div>
        </div>`;
}

// ---- Restore saved state ----
(async () => {
    const savedPath = sessionStorage.getItem('projectPath');
    if (!savedPath) return;
    const res = await fetch('/api/set-directory', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: savedPath }),
    });
    if (!res.ok) {
        sessionStorage.removeItem('projectPath');
        return;
    }
    projectPath.textContent = savedPath;
    await loadTemplates();
    await loadDataFiles();
    const savedTemplate = sessionStorage.getItem('selectedTemplate');
    if (savedTemplate && templateSelect.querySelector(`option[value="${savedTemplate}"]`)) {
        templateSelect.value = savedTemplate;
        templateSelect.dispatchEvent(new Event('change'));
    }
    const savedData = sessionStorage.getItem('selectedData');
    if (savedData && dataSelect.querySelector(`option[value="${savedData}"]`)) {
        dataSelect.value = savedData;
        updateGenerateButton();
    }
})();
