/* AskDocs web UI — vanilla JavaScript, no build step. Talks to the same-origin API. */
(() => {
  'use strict';

  const SUGGESTIONS = [
    { tag: 'Kubernetes', q: 'What are Kubernetes liveness and readiness probes?' },
    { tag: 'RAG', q: 'How does RAG reduce hallucinations?' },
    { tag: 'Docker', q: 'What is the difference between a Docker image and a container?' },
    { tag: 'Observability', q: 'Why should I track token usage?' },
    { tag: 'CI/CD', q: 'How does CI publish the Docker image to ghcr.io?' },
    { tag: 'Serverless', q: 'How does AskDocs run on Vercel?' },
  ];
  const MAX_CHARS = 500;
  const RUNTIMES = { vercel: 'Vercel serverless', kubernetes: 'Kubernetes', docker: 'Docker', local: 'local' };

  const $ = (selector, root = document) => root.querySelector(selector);
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /** Tiny DOM builder. `html` is only ever given sanitized markdown output. */
  function el(tag, attrs = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs)) {
      if (value == null || value === false) continue;
      if (key === 'class') node.className = value;
      else if (key === 'text') node.textContent = value;
      else if (key === 'html') node.innerHTML = value;
      else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? '' : value);
    }
    for (const child of children.flat()) if (child != null) node.append(child);
    return node;
  }

  const ui = {
    thread: $('#thread'),
    empty: $('#empty'),
    form: $('#composer'),
    input: $('#question'),
    send: $('#send'),
    status: $('#status'),
    statusText: $('#status-text'),
    statusExtra: $('#status-extra'),
    docList: $('#doc-list'),
    kbSummary: $('#kb-summary'),
    suggestions: $('#suggestions'),
    newChat: $('#new-chat'),
    sidebar: $('#sidebar'),
    scrim: $('#scrim'),
    charCount: $('#char-count'),
  };
  const state = { busy: false, turn: 0 };

  // ---------------------------------------------------------------- API
  async function api(path, { method = 'GET', body, timeout = 35000 } = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);
    try {
      const res = await fetch(path, {
        method,
        headers: body ? { 'Content-Type': 'application/json' } : undefined,
        body: body ? JSON.stringify(body) : undefined,
        signal: controller.signal,
      });
      const text = await res.text();
      let data = null;
      try { data = text ? JSON.parse(text) : null; } catch { /* not JSON */ }
      if (!res.ok) {
        const detail = data && data.detail;
        const message = Array.isArray(detail) ? detail[0]?.msg : detail;
        throw new Error(message || `Request failed (${res.status})`);
      }
      return data;
    } catch (err) {
      if (err.name === 'AbortError') throw new Error('The server took too long to respond. Please try again.');
      if (err instanceof TypeError) throw new Error('Could not reach the server. Check your connection and try again.');
      throw err;
    } finally {
      clearTimeout(timer);
    }
  }

  // ---------------------------------------------------------------- markdown (safe subset)
  const escapeHtml = (s) =>
    s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

  function inline(text) {
    let t = escapeHtml(text);
    const codes = [];
    t = t.replace(/`([^`]+)`/g, (_, code) => `\u0000${codes.push(code) - 1}\u0000`);
    t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    t = t.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    t = t.replace(/(^|[\s(])\*([^*\s][^*]*?)\*(?=[\s).,;:!?]|$)/g, '$1<em>$2</em>');
    t = t.replace(/\[(\d{1,2}(?:\s*,\s*\d{1,2})*)\]/g, (_, nums) =>
      nums.split(/\s*,\s*/).map((n) => {
        const i = Number.parseInt(n, 10);
        return `<button type="button" class="cite" data-cite="${i}" aria-label="Show source ${i}">${i}</button>`;
      }).join(''));
    return t.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${codes[Number(i)]}</code>`);
  }

  /** Markdown -> readable plain text, for compact source previews. */
  const plainText = (md) => String(md)
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '$1')
    .replace(/(^|\s)\*([^*\s][^*]*?)\*/g, '$1$2')
    .replace(/^\s*[-*+]\s+/gm, '• ')
    .replace(/^#{1,6}\s+/gm, '');

  function renderMarkdown(src) {
    const out = [];
    String(src).replace(/\r\n?/g, '\n').split('```').forEach((block, i) => {
      if (i % 2 === 1) {
        out.push(`<pre><code>${escapeHtml(block.replace(/^[^\n]*\n/, ''))}</code></pre>`);
        return;
      }
      let list = null;
      let para = [];
      const flush = () => { if (para.length) { out.push(`<p>${inline(para.join(' '))}</p>`); para = []; } };
      const close = () => { if (list) { out.push(`</${list}>`); list = null; } };
      for (const raw of block.split('\n')) {
        const line = raw.trim();
        let m;
        if (!line) { flush(); close(); continue; }
        if ((m = line.match(/^#{1,6}\s+(.*)$/))) { flush(); close(); out.push(`<h4>${inline(m[1])}</h4>`); continue; }
        if ((m = line.match(/^(?:[-*•+]|(\d+)[.)])\s+(.*)$/))) {
          const type = m[1] ? 'ol' : 'ul';
          flush();
          if (list !== type) { close(); out.push(`<${type}>`); list = type; }
          out.push(`<li>${inline(m[2])}</li>`);
          continue;
        }
        close();
        para.push(line);
      }
      flush();
      close();
    });
    return out.join('');
  }

  // ---------------------------------------------------------------- status + sidebar
  function setStatus(kind, text, extra = '') {
    ui.status.dataset.state = kind;
    ui.statusText.textContent = text;
    ui.statusExtra.textContent = extra;
  }

  async function loadInfo(attempt = 1) {
    try {
      const info = await api('/info', { timeout: 25000 });
      renderInfo(info);
      setStatus('ready', 'Ready', ` · ${info.index.chunks} sections indexed`);
      return info;
    } catch (err) {
      if (attempt < 3) {
        setStatus('warming', 'Warming up…');
        await sleep(attempt * 1500);
        return loadInfo(attempt + 1);
      }
      setStatus('error', 'API unreachable');
      throw err;
    }
  }

  function renderInfo(info) {
    $('#flow-ingest').textContent = `${info.index.documents} docs split into ${info.index.chunks} sections`;
    $('#flow-embed').textContent = info.embeddings.provider === 'hash'
      ? `Hash embeddings · ${info.embeddings.dim}-d`
      : `${info.embeddings.model} · ${info.embeddings.dim}-d`;
    $('#flow-store').textContent = `Qdrant (${info.vector_store.mode}) · top ${info.top_k} sections`;
    $('#flow-llm').textContent = info.llm.label;
    $('#runtime').textContent = `v${info.version} · running on ${RUNTIMES[info.runtime] || info.runtime}`;
  }

  async function loadDocuments() {
    try {
      const { documents } = await api('/documents');
      ui.docList.replaceChildren(...documents.map(renderDoc));
      ui.kbSummary.textContent = `${documents.length} documents — open one to ask about a section.`;
    } catch {
      ui.kbSummary.textContent = 'Could not load the documents.';
    }
  }

  function renderDoc(doc) {
    const sections = doc.sections.filter((s) => s !== doc.title);
    return el('details', { class: 'doc' },
      el('summary', {}, el('span', { class: 'doc-title', text: doc.title, title: doc.source }),
        el('span', { class: 'pill', text: String(sections.length || 1) })),
      el('div', { class: 'doc-sections' },
        (sections.length ? sections : [doc.title]).map((section) =>
          el('button', {
            type: 'button',
            text: section,
            onclick: () => { closeSidebar(); ask(`Explain “${section}” from the ${doc.title} doc.`); },
          }))));
  }

  function renderSuggestions() {
    ui.suggestions.replaceChildren(...SUGGESTIONS.map(({ tag, q }) =>
      el('button', { type: 'button', class: 'suggestion', onclick: () => ask(q) },
        el('span', { class: 'suggestion-tag', text: tag }),
        el('span', { text: q }))));
  }

  // ---------------------------------------------------------------- asking
  async function ask(raw) {
    const question = String(raw ?? '').trim();
    if (!question || state.busy) return;
    if (question.length > MAX_CHARS) return;

    ui.empty.hidden = true;
    ui.newChat.hidden = false;
    ui.input.value = '';
    autosize();

    const turn = ++state.turn;
    ui.thread.append(el('div', { class: 'msg msg-user' }, el('div', { class: 'bubble', text: question })));
    const card = el('article', { class: 'card msg msg-assistant', 'data-turn': turn, 'aria-busy': 'true' });
    ui.thread.append(card);
    await run(question, card);
  }

  async function run(question, card) {
    setBusy(true);
    card.setAttribute('aria-busy', 'true');
    const progress = showProgress(card);
    scrollToBottom();
    try {
      const res = await api('/query', { method: 'POST', body: { question } });
      await progress.finish();
      renderAnswer(card, res);
    } catch (err) {
      progress.stop();
      renderError(card, err.message, () => run(question, card));
    } finally {
      card.removeAttribute('aria-busy');
      setBusy(false);
      scrollToBottom();
      ui.input.focus({ preventScroll: true });
    }
  }

  function showProgress(card) {
    const steps = [
      ['Embedding your question', 0],
      ['Searching the vector index', 350],
      ['Writing a grounded answer', 800],
    ];
    const items = steps.map(([label]) =>
      el('li', {}, el('span', { class: 'ico', 'aria-hidden': 'true' }), el('span', { text: label })));
    card.replaceChildren(
      el('div', { class: 'card-head' }, el('span', { class: 'badge accent', text: 'Thinking' })),
      el('ol', { class: 'pipeline' }, items));
    const setActive = (index) => items.forEach((li, j) => {
      li.classList.toggle('done', j < index);
      li.classList.toggle('active', j === index);
    });
    const timers = steps.map(([, delay], i) => setTimeout(() => setActive(i), delay));
    return {
      finish: () => { timers.forEach(clearTimeout); setActive(steps.length); return sleep(reducedMotion() ? 0 : 200); },
      stop: () => timers.forEach(clearTimeout),
    };
  }

  const fmtMs = (ms) => (ms < 1 ? '<1 ms' : ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(1)} s`);

  function renderAnswer(card, res) {
    const turn = card.dataset.turn;
    const extractive = res.llm.provider === 'mock';
    const copyBtn = el('button', { type: 'button', class: 'copy', text: 'Copy' });
    copyBtn.addEventListener('click', () => copy(res.answer, copyBtn));

    const engine = extractive
      ? { text: res.degraded ? 'fallback' : 'keyless mode',
          title: res.degraded
            ? 'The LLM provider failed, so sentences were extracted from the documents instead'
            : 'No LLM call: the best-matching sentences are extracted from the documents' }
      : { text: res.llm.label, title: 'Model that wrote this answer' };
    const parts = [
      el('div', { class: 'card-head' },
        el('span', { class: 'badge accent', text: extractive ? 'Extracted answer' : 'Generated answer' }),
        el('span', { class: 'badge', text: engine.text, title: engine.title }),
        copyBtn),
    ];
    if (res.warning) parts.push(el('div', { class: 'warning', role: 'note', text: res.warning }));
    parts.push(el('div', { class: 'answer', html: renderMarkdown(res.answer) }));

    if (res.sources.length) {
      const top = Math.max(...res.sources.map((s) => s.score), 1e-6);
      parts.push(el('h3', { class: 'sources-title', text: `Sources · ${res.sources.length}` }));
      parts.push(el('div', { class: 'sources' }, res.sources.map((s) => renderSource(s, turn, top))));
    }

    const t = res.timings;
    const k = res.tokens;
    parts.push(el('div', { class: 'meta' },
      el('span', {}, 'Retrieve ', el('b', { text: fmtMs(t.retrieve_ms) })),
      el('span', {}, 'Generate ', el('b', { text: fmtMs(t.generate_ms) })),
      el('span', {}, 'Total ', el('b', { text: fmtMs(t.total_ms) })),
      el('span', { title: k.estimated ? 'Estimated (≈4 characters per token)' : 'Reported by the provider' },
        'Tokens ', el('b', { text: `${k.estimated ? '≈' : ''}${k.prompt} in · ${k.completion} out` }))));

    card.replaceChildren(...parts);
    card.classList.add('enter');
  }

  function renderSource(source, turn, top) {
    const section = source.section && source.section !== source.title ? source.section : source.source;
    const width = Math.max(6, Math.round((Math.max(source.score, 0) / top) * 100));
    const card = el('div', { class: 'source', id: `src-${turn}-${source.rank}`, 'data-rank': source.rank },
      el('div', { class: 'source-head' },
        el('span', { class: 'source-rank', text: String(source.rank) }),
        el('div', { class: 'source-name' },
          el('div', { class: 'source-title', text: source.title || source.source }),
          el('div', { class: 'source-section', text: section })),
        el('span', { class: 'source-score', text: source.score.toFixed(2), title: 'Similarity score' })),
      el('div', { class: 'score', 'aria-hidden': 'true' }, el('span', { style: `width:${width}%` })),
      el('p', { class: 'source-text', text: plainText(source.text) }));
    if (source.text.length > 160) {
      const toggle = el('button', { type: 'button', class: 'source-toggle', text: 'Show more', 'aria-expanded': 'false' });
      toggle.addEventListener('click', () => setOpen(card, !card.classList.contains('open')));
      card.append(toggle);
    }
    return card;
  }

  function setOpen(card, open) {
    card.classList.toggle('open', open);
    const toggle = $('.source-toggle', card);
    if (toggle) {
      toggle.textContent = open ? 'Show less' : 'Show more';
      toggle.setAttribute('aria-expanded', String(open));
    }
  }

  function renderError(card, message, retry) {
    card.replaceChildren(
      el('div', { class: 'card-head' }, el('span', { class: 'badge danger', text: 'Something went wrong' })),
      el('p', { class: 'error-text', text: message || 'The request failed.' }),
      el('button', { type: 'button', class: 'btn', text: 'Try again', onclick: retry }));
  }

  async function copy(text, button) {
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = 'Copied';
    } catch {
      button.textContent = 'Copy failed';
    }
    setTimeout(() => { button.textContent = 'Copy'; }, 1500);
  }

  // ---------------------------------------------------------------- composer
  function autosize() {
    ui.input.style.height = 'auto';
    ui.input.style.height = `${Math.min(ui.input.scrollHeight, 200)}px`;
    updateComposer();
  }

  function updateComposer() {
    const n = ui.input.value.length;
    ui.charCount.textContent = n > MAX_CHARS - 100 ? ` · ${n}/${MAX_CHARS}` : '';
    ui.send.disabled = state.busy || !ui.input.value.trim();
  }

  function setBusy(busy) {
    state.busy = busy;
    ui.form.classList.toggle('busy', busy);
    updateComposer();
  }

  function scrollToBottom() {
    ui.thread.scrollTo({ top: ui.thread.scrollHeight, behavior: reducedMotion() ? 'auto' : 'smooth' });
  }

  // ---------------------------------------------------------------- chrome
  function openSidebar() { ui.sidebar.classList.add('open'); ui.scrim.hidden = false; }
  function closeSidebar() { ui.sidebar.classList.remove('open'); ui.scrim.hidden = true; }

  function toggleTheme() {
    const root = document.documentElement;
    const current = root.dataset.theme
      || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    const next = current === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('askdocs-theme', next); } catch { /* storage unavailable */ }
  }

  function newChat() {
    if (state.busy) return;
    ui.thread.replaceChildren(ui.empty);
    ui.empty.hidden = false;
    ui.newChat.hidden = true;
    ui.input.focus();
  }

  // Citation chips jump to (and highlight) their source card.
  ui.thread.addEventListener('click', (event) => {
    const chip = event.target.closest('.cite');
    if (!chip) return;
    const answer = chip.closest('.msg-assistant');
    const target = answer && answer.querySelector(`.source[data-rank="${chip.dataset.cite}"]`);
    if (!target) return;
    setOpen(target, true);
    target.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'nearest' });
    target.classList.remove('flash');
    void target.offsetWidth; // restart the highlight animation
    target.classList.add('flash');
    setTimeout(() => target.classList.remove('flash'), 1600);
  });

  ui.form.addEventListener('submit', (event) => { event.preventDefault(); ask(ui.input.value); });
  ui.input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      ask(ui.input.value);
    }
  });
  ui.input.addEventListener('input', autosize);
  ui.newChat.addEventListener('click', newChat);
  $('#theme-toggle').addEventListener('click', toggleTheme);
  $('#open-sidebar').addEventListener('click', openSidebar);
  $('#close-sidebar').addEventListener('click', closeSidebar);
  ui.scrim.addEventListener('click', closeSidebar);
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape') closeSidebar(); });

  // ---------------------------------------------------------------- start
  renderSuggestions();
  updateComposer();
  loadInfo().catch(() => {}).finally(loadDocuments);
  const shared = new URLSearchParams(window.location.search).get('q');
  if (shared) ask(shared);
})();
