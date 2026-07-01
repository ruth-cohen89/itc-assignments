/* ------------------------------------------------------------------ *
 * Todo++ Pro — frontend
 * All mutations go through fetch() to the Flask API.
 * State comes back from the server; client only stores filter + search.
 * ------------------------------------------------------------------ */

'use strict';

// ── State ──────────────────────────────────────────────────────────
let allTasks = [];          // current full sorted list from server
let currentFilter = 'all';  // 'all' | 'active' | 'completed'
let selectedIndex = -1;     // cursor in the visible list
let canUndo = false;
let canRedo = false;

// ── DOM refs ───────────────────────────────────────────────────────
const taskList   = document.getElementById('task-list');
const emptyMsg   = document.getElementById('empty-msg');
const newTitle   = document.getElementById('new-title');
const addError   = document.getElementById('add-error');
const searchBox  = document.getElementById('search-box');
const filterBtns = document.querySelectorAll('.filter-btn');
const latencyLog = document.getElementById('latency-log');
const MAX_LATENCY_ENTRIES = 10;

// ── Latency helpers ────────────────────────────────────────────────
function logLatency(label, ms) {
  const p = document.createElement('p');
  p.textContent = `${label}: ${ms.toFixed(1)} ms`;
  latencyLog.prepend(p);
  while (latencyLog.children.length > MAX_LATENCY_ENTRIES) {
    latencyLog.removeChild(latencyLog.lastChild);
  }
}

// ── API helpers ────────────────────────────────────────────────────
async function apiFetch(url, opts = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  });
  return res.json();
}

// ── Visible list (filter + search intersection) ────────────────────
function visibleTasks() {
  const query = searchBox.value.trim().toLowerCase();
  return allTasks.filter(t => {
    if (currentFilter === 'active'    && t.completed) return false;
    if (currentFilter === 'completed' && !t.completed) return false;
    if (query && !t.title.toLowerCase().includes(query)) return false;
    return true;
  });
}

// ── Render ─────────────────────────────────────────────────────────
function render() {
  const visible = visibleTasks();
  taskList.innerHTML = '';
  emptyMsg.hidden = visible.length > 0;

  // Clamp selected index
  if (selectedIndex >= visible.length) selectedIndex = visible.length - 1;

  const frag = document.createDocumentFragment();
  visible.forEach((task, idx) => {
    const li = buildTaskItem(task, idx === selectedIndex);
    frag.appendChild(li);
  });
  taskList.appendChild(frag);
}

function buildTaskItem(task, isSelected) {
  const li = document.createElement('li');
  li.className = 'task-item' +
    (task.completed ? ' completed' : '') +
    (task.pinned    ? ' pinned'    : '') +
    (isSelected     ? ' selected'  : '');
  li.dataset.id = task.id;
  li.setAttribute('role', 'listitem');

  // Checkbox
  const cb = document.createElement('input');
  cb.type = 'checkbox';
  cb.checked = task.completed;
  cb.setAttribute('aria-label', `Toggle: ${task.title}`);
  cb.addEventListener('change', () => timed('toggle', () => doToggle(task.id)));
  li.appendChild(cb);

  // Title span (click to edit)
  const span = document.createElement('span');
  span.className = 'task-title';
  span.textContent = task.title;
  span.setAttribute('aria-label', task.title);
  span.addEventListener('click', () => startEdit(li, task));
  li.appendChild(span);

  // Pin button
  const pinBtn = document.createElement('button');
  pinBtn.className = 'pin-btn' + (task.pinned ? ' pinned' : '');
  pinBtn.title = task.pinned ? 'Unpin' : 'Pin';
  pinBtn.setAttribute('aria-label', task.pinned ? 'Unpin task' : 'Pin task');
  pinBtn.innerHTML = '📌';
  pinBtn.addEventListener('click', () => timed('pin/unpin', () => doPin(task.id)));
  li.appendChild(pinBtn);

  // Delete button
  const delBtn = document.createElement('button');
  delBtn.className = 'del-btn';
  delBtn.title = 'Delete';
  delBtn.setAttribute('aria-label', 'Delete task');
  delBtn.textContent = '🗑';
  delBtn.addEventListener('click', () => doDelete(task.id));
  li.appendChild(delBtn);

  return li;
}

// ── Inline edit ────────────────────────────────────────────────────
function startEdit(li, task) {
  // Replace span with input
  const span = li.querySelector('.task-title');
  if (!span) return;

  const input = document.createElement('input');
  input.type = 'text';
  input.className = 'task-edit-input';
  input.value = task.title;
  input.setAttribute('aria-label', 'Edit task title');
  li.replaceChild(input, span);

  // Error placeholder
  const errSpan = document.createElement('span');
  errSpan.className = 'inline-error';
  li.insertBefore(errSpan, input.nextSibling);

  input.focus();
  input.select();

  let committed = false;

  const commit = async () => {
    if (committed) return;
    committed = true;
    const newVal = input.value;
    const data = await apiFetch(`/api/tasks/${task.id}`, {
      method: 'PUT',
      body: JSON.stringify({ title: newVal }),
    });
    if (data.error) {
      // Keep edit open, show error
      committed = false;
      errSpan.textContent = data.error;
      input.focus();
      return;
    }
    applyState(await apiFetch('/api/tasks'));
  };

  const cancel = () => {
    if (committed) return;
    committed = true;
    applyState({ tasks: allTasks, canUndo, canRedo });
  };

  input.addEventListener('keydown', e => {
    if (e.key === 'Enter')  { e.preventDefault(); commit(); }
    if (e.key === 'Escape') { e.preventDefault(); cancel(); }
  });
  input.addEventListener('blur', () => {
    // Slight delay so Enter keydown can set committed=true first
    setTimeout(() => { if (!committed) commit(); }, 80);
  });
}

// ── Apply server state ─────────────────────────────────────────────
function applyState(data) {
  if (data.tasks !== undefined) allTasks = data.tasks;
  if (data.canUndo !== undefined) canUndo = data.canUndo;
  if (data.canRedo !== undefined) canRedo = data.canRedo;
  render();
}

// ── Mutations ──────────────────────────────────────────────────────
async function doAdd() {
  const title = newTitle.value;
  addError.textContent = '';
  const data = await apiFetch('/api/tasks', {
    method: 'POST',
    body: JSON.stringify({ title }),
  });
  if (data.error) {
    addError.textContent = data.error;
    return;
  }
  newTitle.value = '';
  applyState(await apiFetch('/api/tasks'));
}

async function doToggle(id) {
  const data = await apiFetch(`/api/tasks/${id}/toggle`, { method: 'POST' });
  if (!data.error) applyState(await apiFetch('/api/tasks'));
}

async function doDelete(id) {
  await apiFetch(`/api/tasks/${id}`, { method: 'DELETE' });
  applyState(await apiFetch('/api/tasks'));
}

async function doPin(id) {
  const data = await apiFetch(`/api/tasks/${id}/pin`, { method: 'POST' });
  if (!data.error) applyState(await apiFetch('/api/tasks'));
}

async function doUndo() {
  applyState(await apiFetch('/api/undo', { method: 'POST' }));
}

async function doRedo() {
  applyState(await apiFetch('/api/redo', { method: 'POST' }));
}

// ── Timed wrapper ──────────────────────────────────────────────────
async function timed(label, fn) {
  const t0 = performance.now();
  await fn();
  const ms = performance.now() - t0;
  logLatency(label, ms);
}

// ── Filter ────────────────────────────────────────────────────────
filterBtns.forEach(btn => {
  btn.addEventListener('click', () => {
    const t0 = performance.now();
    currentFilter = btn.dataset.filter;
    selectedIndex = -1;
    searchBox.value = '';
    filterBtns.forEach(b => {
      b.classList.toggle('active', b === btn);
      b.setAttribute('aria-pressed', b === btn ? 'true' : 'false');
    });
    render();
    logLatency('filter', performance.now() - t0);
  });
});

// ── Search ────────────────────────────────────────────────────────
let searchTimer = null;
searchBox.addEventListener('input', () => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    const t0 = performance.now();
    selectedIndex = -1;
    render();
    logLatency('search', performance.now() - t0);
  }, 150);
});

// ── Seed ──────────────────────────────────────────────────────────
document.getElementById('btn-seed').addEventListener('click', async () => {
  const t0 = performance.now();
  applyState(await apiFetch('/api/seed', { method: 'POST' }));
  logLatency('seed', performance.now() - t0);
});

// ── Export ────────────────────────────────────────────────────────
document.getElementById('btn-export').addEventListener('click', () => {
  window.location.href = '/api/export';
});

// ── Import ────────────────────────────────────────────────────────
const importFile = document.getElementById('import-file');
document.querySelector('.import-label').addEventListener('click', () => importFile.click());

importFile.addEventListener('change', async () => {
  const file = importFile.files[0];
  if (!file) return;
  const text = await file.text();
  const data = await apiFetch('/api/import', {
    method: 'POST',
    body: JSON.stringify({ json: text }),
  });
  if (data.skipped && data.skipped.length > 0) {
    console.log(`Import skipped ${data.skipped.length} entries:`, data.skipped);
  }
  applyState(data);
  importFile.value = '';
});

// ── Keyboard ──────────────────────────────────────────────────────
document.addEventListener('keydown', e => {
  const inSearch = document.activeElement === searchBox;
  const inInput  = ['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName) && !inSearch;

  // Undo / Redo
  if ((e.ctrlKey || e.metaKey) && e.key === 'z' && !e.shiftKey) {
    e.preventDefault();
    doUndo();
    return;
  }
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'Z') {
    e.preventDefault();
    doRedo();
    return;
  }
  // Also handle Ctrl+Shift+z (lowercase z) for cross-platform
  if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'z') {
    e.preventDefault();
    doRedo();
    return;
  }

  // / to focus search (only when not already in search or other input)
  if (e.key === '/' && !inSearch && !inInput) {
    e.preventDefault();
    searchBox.focus();
    return;
  }

  // Esc to blur + clear search
  if (e.key === 'Escape' && inSearch) {
    searchBox.value = '';
    searchBox.blur();
    render();
    return;
  }

  if (inInput || inSearch) return;

  const visible = visibleTasks();

  // Arrow navigation
  if (e.key === 'ArrowDown' || e.key === 'Down') {
    e.preventDefault();
    selectedIndex = Math.min(selectedIndex + 1, visible.length - 1);
    render();
    return;
  }
  if (e.key === 'ArrowUp' || e.key === 'Up') {
    e.preventDefault();
    selectedIndex = Math.max(selectedIndex - 1, 0);
    render();
    return;
  }

  // Space to toggle selected
  if (e.key === ' ' && selectedIndex >= 0 && selectedIndex < visible.length) {
    e.preventDefault();
    timed('toggle', () => doToggle(visible[selectedIndex].id));
    return;
  }
});

// Enter in new-title input → add
newTitle.addEventListener('keydown', e => {
  if (e.key === 'Enter') { e.preventDefault(); doAdd(); }
});
document.getElementById('btn-add').addEventListener('click', doAdd);

// ── Boot ──────────────────────────────────────────────────────────
(async () => {
  applyState(await apiFetch('/api/tasks'));
})();
