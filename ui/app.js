'use strict'
const $ = (q) => document.querySelector(q),
  $$ = (q) => Array.from(document.querySelectorAll(q))
const E = (v) =>
  String(v ?? '').replace(
    /[<>&"']/g,
    (a) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&#39;' })[a],
  )
const I = (n, cls = '') =>
  `<svg aria-hidden="true" class="ico ${cls}" viewBox="0 0 24 24">${ICONS[n] || ICONS.Zap}</svg>`
const btn = (a, label, icon = '', cls = 'btn', v = '') =>
  `<button type="button" class="${cls}" data-act="${a}" data-v="${E(v)}" title="${E(label)}" aria-label="${E(label)}">${icon ? I(icon) : ''}${cls.includes('icon') ? '' : E(label)}</button>`
const icon = (a, label, n, v = '') => btn(a, label, n, 'icon', v)
const tag = (s) => `<span class="tag ${E(s)}">${s === 'running' ? '<i class="dot"></i>' : ''}${E(s)}</span>`
const empty = (i, title, text, action = '') =>
  `<div class="empty">${I(i)}<h3>${E(title)}</h3><p>${E(text)}</p>${action}</div>`
const row = (a, v, i, title, body = '', right = '') =>
  `<button class="rowbtn" data-act="${a}" data-v="${E(v)}">${I(i, 'big')}<span class="fill"><strong class="clip">${E(title)}</strong><small class="clip">${E(body)}</small></span>${right || I('ChevronRight')}</button>`
const fmt = (t) =>
  new Date(t * 1000).toLocaleString([], {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
const clock = (t) => new Date(t * 1000).toLocaleTimeString()
const size = (n) =>
  n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n > 1024 ? (n / 1024).toFixed(1) + ' KB' : n + ' B'
const get = (k) => localStorage.getItem('va.' + k) || '',
  set = (k, v) => localStorage.setItem('va.' + k, v)
const modal = $('#modal'),
  main = $('#main')
const launchOptions = new URLSearchParams(location.search)
let key = location.hash.slice(1) || sessionStorage.getItem('venom') || ''
if (key) {
  sessionStorage.setItem('venom', key)
  history.replaceState(null, '', location.pathname + (launchOptions.has('tour') ? '?tour' : ''))
}
let p = Number(get('project')) || 1,
  cfg,
  st,
  page = 'home',
  detail = null,
  selected = [],
  parent = 0,
  agent = 'Atlas',
  mode = 'Agent',
  model = get('model') || 'local'
let draft = '',
  filter = 'all',
  sub = 'General',
  busy = false,
  savedUrls = [],
  seen = new Map(),
  focusId = 0
let accent = get('accent') || '#71f4c1',
  mic,
  camera,
  roadmap,
  lastJobRender = '',
  currentFile,
  tmpVoice = false
const pages = {
  board: ['Task board', 'ListChecks'],
  home: ['Mission control', 'LayoutDashboard'],
  os: ['Venom OS', 'Monitor'],
  hub: ['Studio', 'Layers'],
  dive: ['VenomDive', 'Crosshair'],
  runs: ['Activity', 'Activity'],
  automations: ['Automations', 'Workflow'],
  agents: ['Agents', 'Bot'],
  memory: ['Memory', 'Brain'],
  files: ['Files', 'Folder'],
  tools: ['Toolbox', 'Boxes'],
  settings: ['Settings', 'Settings'],
  job: ['Mission', 'Terminal'],
  coverage: ['Feature map', 'ListChecks'],
}
async function api(action, data = {}) {
  let res = await fetch('/api', {
    method: 'POST',
    headers: { 'X-Venom': key, 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, p, data }),
  })
  let x = await res.json()
  if (!res.ok) throw Error(x.error || 'Connection failed')
  return x
}
let timer
function toast(t) {
  let el = $('#toast')
  if (modal.open && $('#err')) {
    $('#err').textContent = t
    return
  }
  el.textContent = t
  el.className = 'show'
  clearTimeout(timer)
  timer = setTimeout(() => (el.className = ''), 4000)
}
function error(e) {
  toast(e.message || String(e))
}
function popup(title, body, wide = false) {
  modal.className = wide ? 'wide' : ''
  modal.innerHTML = `<div class="split"><h2>${E(title)}</h2>${icon('close', 'Close', 'X')}</div><div class="stack">${body}<div class="err" id="err" role="alert"></div></div>`
  if (!modal.open) modal.showModal()
  const input = modal.querySelector('input:not([type=checkbox]),textarea')
  if (input) input.focus()
}
function close() {
  modal.close()
}
function release() {
  if (stopAudio) stopAudio(false)
  if (camera) {
    camera.getTracks().forEach((t) => t.stop())
    camera = null
  }
  savedUrls.forEach((u) => URL.revokeObjectURL(u))
  savedUrls = []
}
modal.addEventListener('close', () => {
  if (!modal.open) release()
})
modal.onclick = (e) => {
  if (e.target === modal && e.offsetX < 0) close()
}
function notice(text) {
  if (window.Notification?.permission === 'granted') new Notification('Venom Agent', { body: text })
}
async function refresh() {
  const rp = p,
    x = await api('state')
  if (rp !== p) return
  st = x
  if (!Object.hasOwn(st.roles, agent)) agent = 'Atlas'
  for (let job of st.jobs.slice(0, 50)) {
    let prev = seen.get(job.id)
    if (
      ((prev && prev !== job.status) || (!prev && job.schedule && job.created > Date.now() / 1000 - 8)) &&
      ['waiting', 'done', 'failed', 'partial', 'blocked'].includes(job.status)
    ) {
      let text =
        (job.status === 'waiting'
          ? 'Approval required'
          : job.status === 'done'
            ? 'Completed'
            : job.status === 'partial'
              ? 'Partially completed'
              : job.status === 'blocked'
                ? 'Blocked'
                : 'Failed') +
        ' · ' +
        job.prompt.slice(0, 100)
      if (!modal.open && job.id !== focusId) toast(text)
      if ('Notification' in window && get('notifications') === 'yes') notice(text)
    }
    seen.set(job.id, job.status)
  }
}
function shell() {
  let project = st.projects.find((i) => i.id === p),
    pending = st.jobs.filter((j) => j.status === 'waiting').length,
    live = st.jobs.filter((j) => ['queued', 'running'].includes(j.status)).length
  let recent = st.jobs.slice(0, 5)
  $('#side').innerHTML =
    `<div class="brand"><img src="venom.svg" alt=""><span>Venom <b>Agent</b></span>${icon('menu', 'Toggle sidebar', 'PanelLeft')}</div>
 <button class="primary new" data-act="new">${I('Plus')} New mission <kbd>Alt N</kbd></button>
 ${['home', 'os', 'hub', 'dive', 'runs', 'board', 'agents', 'automations', 'memory', 'files', 'tools'].map((k) => `<button class="nav ${page === k || (page === 'job' && k === 'runs') ? 'active' : ''}" data-act="go" data-v="${k}">${I(pages[k][1])}${pages[k][0]}${k === 'runs' && pending + live ? `<span class="count">${pending + live}</span>` : ''}</button>`).join('')}
 <div class="sidehide"><span class="cap lab">${recent.length ? 'Recent missions' : 'Shortcuts'}</span>
 ${recent.length ? recent.map((j) => `<button class="nav rec" data-act="job" data-v="${j.id}">${I(j.pinned ? 'Pin' : j.status === 'waiting' ? 'Clock' : 'MessageSquare')}<span class="clip">${E(j.prompt)}</span></button>`).join('') : btn('prefill', 'Project brief', 'ClipboardList', 'nav rec', '/brief') + btn('prefill', 'Calculator', 'Calculator', 'nav rec', '/calc ') + btn('go', 'Feature map', 'ListChecks', 'nav rec', 'coverage')}</div>
 <div class="foot">${btn('search', 'Search', 'Search', 'nav') + btn('go', 'Settings', 'Settings', 'nav', 'settings')}
 <div class="owner flex"><div class="avatar">V</div><div class="fill"><strong>Local operator</strong><small>Private workspace</small></div>${icon('projects', 'Switch project', 'ChevronsUpDown')}</div></div>`
  $('#top').innerHTML =
    `<button class="onlyMobile icon" data-act="menu" aria-label="Open menu">${I('Menu')}</button>
 <button class="project" data-act="projects">${I('FolderKanban')}<span class="clip">${E(project.name)}</span>${I('ChevronDown')}</button><span class="crumb">/</span><span class="clip">${pages[page][0]}</span>
 <div class="fill"></div><button class="status island13" aria-label="Expand live activity" data-act="os13Island"><i class="dot"></i><span>${pending ? pending + ' need approval' : live ? live + ' active' : 'System online'}</span></button>
 <i class="divider"></i><span class="diveShortcut">${icon('diveToggle', 'Toggle controller (Alt V)', 'Crosshair')}</span>${icon('search', 'Search (Ctrl K)', 'Search')}<button class="icon ${pending ? 'badge' : ''}" data-act="alerts" aria-label="Notifications">${I('Bell')}</button>${icon('stop', 'Stop all work', 'CirclePause')}`
}
function show(k, scroll = true) {
  if (page === 'os') OS13.leave()
  if (page === 'hub') {
    hubVersion++
    clearInterval(roomTimer)
    clearTimeout(editorTimer)
  }
  if (page === 'dive') releaseDive()
  page = k
  if (k !== 'job') {
    detail = null
    focusId = 0
  }
  document.body.classList.remove('showmenu')
  shell()
  if (scroll) main.scrollTop = 0
  if (page === 'home') {
    main.innerHTML = `<section class="home"><div class="core"><canvas id="orb" aria-hidden="true"></canvas></div>
   <h1>What's the <span>mission?</span></h1><p class="intro">${model === 'local' ? 'Run local tools, analyze files, or automate a workflow.' : 'Give Venom a goal and follow the work as it happens.'}</p>
   <div class="center">${composer()}
    <div class="suggest"><div class="split"><span>Quick start</span><button data-act="go" data-v="tools">All tools ${I('ArrowUpRight')}</button></div>
    <div class="cards">${[
      ['ClipboardList', 'Plan a project', 'Turn a goal into steps', '#64eeb0', 'plan'],
      ['Files', 'Summarize files', 'Extract the key points', '#b09bff', 'summarize'],
      ['ChartSpline', 'Analyze data', 'Explore a sample CSV', '#68bcff', 'sample'],
    ]
      .map(
        ([i, t, s, col, v], k) =>
          `<button class="card" data-act="starter" data-v="${v}" style="--col:${col}">${art(k)}${I(i)}<strong>${t}</strong><small>${s}</small></button>`,
      )
      .join('')}</div></div></div>
   <div class="homehint"><kbd>Ctrl K</kbd> Search workspace <span>·</span> <kbd>/</kbd> Browse commands</div></section>`
    OS13.orb($('#orb'), accent)
    bindInput()
  } else if (page === 'job') renderJob()
  else if (page === 'os') OS13.mount()
  else if (page === 'hub') hubPage().catch(error)
  else if (page === 'dive') diveStudio()
  else if (page === 'runs') runs()
  else if (page === 'board') board()
  else if (page === 'automations') automations()
  else if (page === 'memory') memories()
  else if (page === 'files') fileList()
  else if (page === 'agents') agents()
  else if (page === 'tools') toolbox()
  else if (page === 'settings') settings()
  else if (page === 'coverage') coverage().catch(error)
}
function composer() {
  let label = model === 'local' ? 'Local tools' : model === 'auto' ? 'Auto routing' : model.split(' / ').pop()
  return `<section class="compose">
  <div class="att">${selected.map((f) => `<button class="chip" data-act="remove" data-v="${f.id}">${I('Paperclip')}<span class="clip">${E(f.name)}</span>${I('X')}</button>`).join('')}
  ${agent !== 'Atlas' ? btn('chooseAgent', agent, 'Bot', 'chip') : ''}${parent ? btn('unparent', 'Follow-up #' + parent, 'X', 'chip') : ''}</div>
  <textarea id="prompt" aria-label="Mission" placeholder="${['Workflow', 'Independent', 'Master'].includes(mode) ? 'One /command per line. Use {{last}} for the last result.' : 'Describe a task or type / for commands…'}">${E(draft)}</textarea>
  <div id="historySuggest" class="line"></div><div class="bar">${icon('add', 'Add files and tools', 'Plus').replace('class="icon"', 'class="icon add"')}
   <button class="picker" data-act="mode">${I('Bot')}<span class="clip">${E(mode)}</span>${I('ChevronDown')}</button>
   <button class="picker" data-act="model">${I('Cpu')}<span class="clip">${E(label)}</span>${I('ChevronDown')}</button>
   <span class="fill"></span>${icon('os13Review', 'Review draft', 'Brain') + icon('voice', 'Voice input', 'Mic') + btn('submit', 'Start mission', 'ArrowUp', 'primary send icon')}</div>
 </section>`
}
function bindInput() {
  let el = $('#prompt')
  if (!el) return
  el.oninput = () => {
    draft = el.value
    el.style.height = 'auto'
    el.style.height = Math.min(210, Math.max(65, el.scrollHeight)) + 'px'
    let box = $('#historySuggest')
    if (box) {
      box.innerHTML =
        draft.startsWith('/') && !draft.includes('\n')
          ? [
              ...new Set(
                st.jobs
                  .filter(
                    (j) =>
                      j.prompt.length < 180 &&
                      j.prompt.startsWith(draft) &&
                      j.prompt !== draft &&
                      !j.prompt.includes('\n'),
                  )
                  .map((j) => j.prompt),
              ),
            ]
              .slice(0, 3)
              .map((x) => btn('prefill', x, 'History', 'chip', x))
              .join('')
          : ''
    }
    if (draft === '/') toast('Type a command or press Ctrl K to browse tools.')
  }
  el.onkeydown = (e) => {
    if (
      e.key === 'Enter' &&
      !e.shiftKey &&
      !e.isComposing &&
      (!['Workflow', 'Independent', 'Master'].includes(mode) || e.ctrlKey || e.metaKey)
    ) {
      e.preventDefault()
      action('submit').catch(error)
    }
  }
  el.onpaste = (e) => {
    if (e.clipboardData.files.length) {
      e.preventDefault()
      upload([...e.clipboardData.files], true).catch(error)
    }
  }
}
function repaintComposer() {
  if (!$('.compose')) return
  $('.compose').outerHTML = composer()
  bindInput()
}
function pageHead(title, body, act = '', content = '') {
  main.innerHTML = `<section class="page"><div class="split pagehead"><div><h1>${E(title)}</h1><p>${E(body)}</p></div><div class="actions">${act}</div></div>${content}</section>`
}
function searchList(label, items) {
  return `<input type="search" id="find" placeholder="${E(label)}" aria-label="${E(label)}"><div id="items" class="stack">${items}</div>`
}
function searchBind() {
  let input = $('#find')
  if (input)
    input.oninput = () => {
      for (let child of $('#items').children)
        child.hidden = !child.textContent.toLowerCase().includes(input.value.toLowerCase())
    }
}
function jobRow(j) {
  return row(
    'job',
    j.id,
    j.pinned ? 'Pin' : j.status === 'waiting' ? 'Clock3' : 'Terminal',
    j.prompt,
    fmt(j.created) + ' · ' + j.agent + ' · ' + j.mode,
    tag(j.status),
  )
}
function runs() {
  let list = st.jobs.filter(
    (j) =>
      filter === 'all' ||
      (filter === 'active'
        ? ['running', 'queued', 'paused', 'waiting'].includes(j.status)
        : filter === j.status),
  )
  pageHead(
    'Activity',
    'Inspect missions, review approvals and resume interrupted work.',
    btn('new', 'New mission', 'Plus', 'primary'),
    `<div class="line tabs">${['all', 'active', 'waiting', 'done', 'partial', 'blocked', 'failed', 'cancelled'].map((k) => btn('filter', k[0].toUpperCase() + k.slice(1), '', 'chip ' + (filter === k ? 'on' : ''), k)).join('')}</div>
 <div class="stack">${list.length ? searchList('Search missions', list.map(jobRow).join('')) : empty('Activity', 'No matching missions', 'Your runs and their outcomes will appear here.', btn('new', 'New mission', 'Plus'))}</div>`,
  )
  searchBind()
}
async function openJob(j) {
  j = Number(j)
  const r = await api('job', { id: j })
  focusId = j
  detail = r
  lastJobRender = JSON.stringify(r)
  close()
  show('job')
}
function renderJob() {
  const j = detail
  if (!j) return
  const controls =
    {
      queued: ['prioritize', 'pause', 'cancel'],
      running: ['pause', 'cancel'],
      waiting: ['approve', 'cancel'],
      paused: ['resume', 'cancel'],
    }[j.status] || []
  const control = (cmd) =>
    btn(
      'control',
      { prioritize: 'Run next', pause: 'Pause', cancel: 'Cancel', approve: 'Approve once', resume: 'Resume' }[
        cmd
      ],
      { prioritize: 'ArrowUp', pause: 'Pause', cancel: 'X', approve: 'Check', resume: 'Play' }[cmd],
      cmd === 'approve' ? 'primary' : 'btn',
      cmd,
    )
  pageHead(
    'Mission #' + j.id,
    fmt(j.created) +
      ' · ' +
      j.agent +
      ' · ' +
      j.mode +
      ' · ' +
      (j.model === 'local' ? 'Local tools' : j.model),
    btn('os13Inspect', 'Context', 'Brain', 'chip', j.id) +
      btn('os13Replay', 'Replay', 'Play', 'chip', j.id) +
      icon('pin', j.pinned ? 'Unpin' : 'Pin', 'Pin') +
      (['Master', 'Workflow', 'Independent'].includes(j.mode) &&
      ['failed', 'cancelled', 'blocked', 'partial'].includes(j.status)
        ? hb('Resume', 'Recover', 'Play', j.id)
        : '') +
      btn('rerun', 'Run again', 'RotateCcw') +
      btn('editRun', 'Edit', 'Pencil'),
    `<div class="rungrid"><div class="stack"><div class="tile stack"><div class="split">${tag(j.status)}<div class="actions">${controls
      .filter((x) => x !== 'approve')
      .map(control)
      .join('')}</div></div>
 <div class="prompt">${E(j.prompt)}</div><div class="line">${j.parent ? btn('job', 'Parent #' + j.parent, 'GitBranch', 'chip', j.parent) : ''}${j.files.map((i) => btn('view', st.files.find((f) => f.id === i)?.name || 'Version #' + i, 'Paperclip', 'chip', i)).join('')}</div></div>
 ${j.approval ? `<div class="alert"><h3>Approval required</h3><p>Review the complete action below. It runs once if you approve.</p><pre>${E(j.approval)}</pre><div class="line">${control('approve') + control('cancel')}</div></div>` : ''}
 ${
   j.answer
     ? `<article class="tile stack"><div class="split"><h3>${j.verified ? 'Verified totals' : j.status === 'partial' ? 'Partial result' : j.status === 'blocked' ? 'Provider declined' : j.status === 'failed' ? 'Could not finish' : 'Result'}</h3><div class="actions">${icon('copy', 'Copy result', 'Copy') + icon('speak', 'Read aloud or stop', 'Volume2') + icon('tofile', 'Save as file', 'Save') + icon('saveMemory', 'Save to memory', 'Brain')}</div></div><div class="result">${E(j.answer)}</div>
 <div class="line">${j.issues?.length ? btn('fixSteps', 'Review incomplete steps', 'Pencil') : ''}${j.draft ? btn('importDraft', j.draft.kind === 'role' ? 'Review agent' : 'Review tasks', 'Plus') : ''}${j.status === 'done' && j.prompt.startsWith('/workflow ') ? btn('draftWorkflow', 'Review workflow', 'Workflow') : ''}${btn('follow', 'Follow up', 'MessageSquare', 'primary') + btn('scheduleRun', 'Schedule', 'CalendarClock') + btn('rate', j.rating ? 'Rated ' + j.rating.rating + '/5' : 'Rate', 'Star')}</div></article>`
     : ''
 }
 ${j.artifacts.length ? `<div class="stack"><span class="cap">Outputs</span>${j.artifacts.map((f) => row('view', f.id, 'FileText', f.name, f.mime)).join('')}</div>` : ''}
 </div><div class="tile"><div class="split"><h3>Timeline</h3>${icon('log', 'Export log', 'Download')}</div><div class="timeline">${j.events.map((e) => `<div class="event"><div class="split"><strong>${E(e.stage)}</strong><small>${clock(e.ts)}</small></div><p>${E(e.detail)}</p></div>`).join('')}</div></div></div>`,
  )
}
function toolsRows() {
  return cfg.tools
    .map((t) =>
      row('prefill', '/' + t.name + ' ', t.approval ? 'ShieldCheck' : 'Terminal', '/' + t.name, t.help),
    )
    .join('')
}
function toolbox() {
  pageHead(
    'Toolbox',
    'Choose a command to add it to your mission. Optional tools depend on your setup.',
    btn('go', 'Feature map', 'ListChecks', 'btn', 'coverage'),
    `<div class="stack">${searchList('Search ' + cfg.tools.length + ' commands', toolsRows())}</div>`,
  )
  searchBind()
}
function agents() {
  pageHead(
    'Agents',
    'Select a role for model-powered missions. Local commands follow their own rules.',
    btn('role', 'New agent', 'Plus', 'primary'),
    `<div class="grid">${Object.entries(st.roles)
      .map(
        ([n, b], k) =>
          `<div class="tile stack ${n === agent ? 'picked' : ''}"><div class="split"><span class="flex">${I(['Orbit', 'Network', 'Telescope', 'CodeXml', 'Shield', 'ScanEye', 'AudioLines', 'WandSparkles', 'Timer', 'Database', 'Workflow', 'Calculator', 'BadgeCheck', 'Cpu', 'Wrench'][k] || 'Bot', 'big')}<h3 class="clip">${E(n)}</h3></span>${icon('clone', 'Clone', 'Copy', n)}</div><p class="wrap">${E(b)}</p><div class="line">${btn('useAgent', 'Start with ' + n, 'ArrowUpRight', 'chip', n)}${cfg.base.includes(n) ? '' : icon('role', 'Edit', 'Pencil', n) + icon('roleHistory', 'Versions', 'History', n)}</div></div>`,
      )
      .join('')}</div>`,
  )
}
function automations() {
  pageHead(
    'Automations',
    'Schedules run while the local service is on. Missed intervals run once after restart.',
    btn('buildFlow', 'Workflow builder', 'Workflow') + btn('schedule', 'Add automation', 'Plus', 'primary'),
    `<div class="stack">${
      st.schedules
        .map(
          (
            s,
          ) => `<div class="tile stack"><div class="split"><span class="flex">${I('CalendarClock', 'big')}<strong>${s.period ? 'Every ' + s.period / 60 + ' min' : 'One time'}</strong></span>${tag(s.active ? 'active' : 'off')}</div><div class="prompt">${E(s.spec.prompt)}</div>
 <div class="split line"><small>${s.active ? 'Next' : 'Scheduled'} · ${fmt(s.due)} · ${E(s.spec.model || 'local')}</small><div class="actions">${btn('runNow', 'Run now', 'Play', 'chip', s.id) + icon('toggle', s.active ? 'Disable' : 'Enable', s.active ? 'Pause' : 'Play', s.id) + icon('forgetSchedule', 'Delete', 'Trash2', s.id)}</div></div></div>`,
        )
        .join('') ||
      empty(
        'CalendarClock',
        'No scheduled missions',
        'Schedule your daily brief, a reminder, or a multi-step workflow.',
        btn('schedule', 'Schedule a brief', 'CalendarClock'),
      )
    }</div>`,
  )
}
function memories() {
  pageHead(
    'Memory',
    'Project-specific facts and preferences. Higher priority notes rank first.',
    btn('graph', 'Connections', 'Network') + btn('memory', 'New memory', 'Plus', 'primary'),
    `<div class="stack">${st.memories.length ? searchList('Search notes and tags', st.memories.map((r) => `<div class="tile stack"><div class="split"><span class="line"><span class="tag">${E(r.tag)}</span><small>#${r.id} · Priority ${r.rank} ${r.expires ? '· Expires ' + fmt(r.expires) : ''}</small></span><div class="actions">${icon('memory', 'Edit', 'Pencil', r.id) + icon('forget', 'Delete', 'Trash2', r.id)}</div></div><div class="result">${E(r.body)}</div></div>`).join('')) : empty('Brain', 'Start your project memory', 'Store a deadline, a preference or a decision to recall later.', btn('memory', 'Add a note', 'Plus'))}</div>`,
  )
  searchBind()
}
function fileList() {
  pageHead(
    'Files',
    'Upload files, edit text and restore earlier versions. Maximum 8 MiB per file.',
    icon('trashList', 'Deleted files', 'Trash2') +
      icon('archive', 'Download project files', 'Archive') +
      btn('newFile', 'New file', 'FilePlus') +
      btn('upload', 'Upload', 'Upload', 'primary'),
    `<div class="stack">${st.files.length ? searchList('Search files', st.files.map((r) => `<div class="tile split"><button data-act="view" data-v="${r.id}" class="flex fill" style="text-align:left">${I(r.mime.startsWith('image') ? 'Image' : 'FileText', 'big')}<span class="fill"><span class="clip" style="display:block">${E(r.name)}</span><small>${size(r.bytes)} · ${fmt(r.ts)}</small></span></button><div class="actions">${icon('attach', 'Use in mission', 'Paperclip', r.id) + icon('versions', 'History', 'History', r.name) + icon('download', 'Download', 'Download', r.id) + icon('trash', 'Remove', 'Trash2', r.id)}</div></div>`).join('')) : empty('Folder', 'Your files live here', 'Import source, documents, images or spreadsheets.', btn('upload', 'Upload files', 'Upload'))}</div>`,
  )
  searchBind()
}
function settings() {
  const tabs = ['General', 'Models', 'Connections', 'Usage', 'Voice']
  let body = ''
  if (sub === 'General') {
    body = `<div class="tile stack"><h3>Workspace</h3><div class="line">${['#71f4c1', '#80caff', '#c3a9ff', '#ffc888'].map((v) => `<button aria-label="Accent ${v}" data-act="accent" data-v="${v}" style="background:${v};border-radius:100%;width:30px;height:30px;color:black">${v === accent ? I('Check') : ''}</button>`).join('')}<small>Accent color</small></div>
  <div class="line">${btn('notifications', get('notifications') === 'yes' ? 'Disable notifications' : 'Enable notifications', 'Bell') + btn('go', 'Feature map', 'ListChecks', 'btn', 'coverage') + btn('projects', 'Projects', 'Folder')}</div></div>
  <div class="tile stack"><h3>Local service</h3><p>${cfg.workers} workers · ${Math.floor(st.seconds / 60)} min uptime · ${size(st.storage)} database · ${size(st.free)} free disk</p>
  <p>Runs on this device. Anyone using your private launch link can access these projects. Files and history are stored in a local SQLite database. Keep private keys in .env, outside project files.</p>
  <div>${btn('stop', 'Stop work and disable all schedules', 'CirclePause', 'btn danger')}</div></div>`
  } else if (sub === 'Models') {
    body = `<div class="tile stack"><h3>${cfg.models.length} configured models</h3><p>Local tools work without a language model. For chat, planning with a model, multi-step tool use and council reviews, configure a provider in .env beside run.py. Restart the server after changes.</p>
  ${cfg.models.map((n) => row('pickModel', n, 'Cpu', n, 'Use in a new mission')).join('')}
  <h3>Ollama</h3><div><button class="btn" data-act="discover">Discover installed models</button></div><p>Start Ollama and set an installed model ID.</p><pre class="snippet">OLLAMA_MODELS=your-installed-model</pre>
  <h3>OpenRouter</h3><pre class="snippet">OPENROUTER_API_KEY=your-key
OPENROUTER_MODELS=provider/model-id</pre>
  <h3>Compatible service</h3><pre class="snippet">MODEL_URL=https://your-provider.example/v1
MODEL_IDS=model-a,model-b
MODEL_KEY=your-key</pre>
  <p>Model runs can transmit your request, selected attachments, follow-up history, tool output and ${cfg.memory ? 'relevant project notes' : 'no project notes'} to the selected service. Auto routing may use any configured endpoint. Keep sensitive material out of model runs.</p></div>`
  } else if (sub === 'Connections') {
    body = `<div class="tile stack"><h3>Optional dependencies</h3>${Object.entries(cfg.inventory)
      .map(([n, b]) => `<div class="split"><span>${E(n)}</span>${tag(b ? 'available' : 'missing')}</div>`)
      .join(
        '',
      )}<p>Detected on the host. Availability does not verify credentials or external processes.</p></div><div class="tile stack"><h3>Connections with credentials or URLs</h3><p>${E(cfg.connections.join(', ') || 'None configured')}</p><h3>Allowed web hosts</h3><p>${E(cfg.domains.join(', ') || 'No hosts enabled. Set WEB_HOSTS in .env.')}</p></div>`
  } else if (sub === 'Usage') {
    body = `<div class="tile stack"><h3>All projects · Last 24 hours</h3><div class="stat">${st.used} / ${cfg.daily} model calls</div><p>Limit per mission: ${cfg.limit} calls. Up to ${cfg.context.toLocaleString()} input characters and ${cfg.output} requested output tokens per call. These are call limits, not billing caps.</p></div><h3>Current project · All time</h3>${st.usage.map((r) => `<div class="tile stack"><strong>${E(r.model)}</strong><p>${r.success} of ${r.requests} requests successful · ${r.seconds?.toFixed(2) || '—'} s average · ${r.tokens} reported tokens<br>${r.priced ? 'Estimated $' + r.cost.toFixed(5) + ' for ' + r.priced + ' priced calls' : 'Cost unknown. Set PRICES_JSON to estimate it.'}</p></div>`).join('') || '<p>No model calls yet.</p>'}`
  } else {
    body = `<div class="tile stack"><h3>Voice options</h3><p>Browser dictation may use an online speech service. Speech availability depends on this browser and device.</p><label>Input language<input id="lang" value="${E(get('lang') || 'en-US')}"></label>
  <label>Read-aloud voice<select id="voiceChoice"><option value="">System default</option>${(window.speechSynthesis?.getVoices() || []).map((v) => `<option ${get('voice') === v.name ? 'selected' : ''}>${E(v.name)}</option>`).join('')}</select></label>
  <label>Pronunciation replacements, one per line<textarea id="dictionary" placeholder="API=A P I">${E(get('dictionary'))}</textarea></label>
  <label><input id="quiet" type="checkbox" ${get('quiet') === 'yes' ? 'checked' : ''}> Quiet playback</label><div>${btn('voiceSettings', 'Save voice options', 'Check', 'primary')}</div></div>`
  }
  pageHead(
    'Settings',
    'Configure your local workspace and inspect runtime capabilities.',
    '',
    `<div class="line tabs">${tabs.map((k) => btn('tab', k, '', 'chip ' + (k === sub ? 'on' : ''), k)).join('')}</div><div class="stack">${body}</div>`,
  )
}
async function coverage() {
  if (!roadmap) roadmap = await (await fetch('/features.json')).json()
  if (page !== 'coverage') return
  let status = ['Included', 'Optional', 'Partial', 'Planned']
  pageHead(
    'Feature map',
    roadmap.length + ' features and ideas, with setup requirements and limits.',
    '',
    `<div class="line tabs">${status.map((s) => btn('findTag', s + ' · ' + roadmap.filter((r) => r.status === s).length, '', 'chip', s)).join('')}</div>
  <div class="stack">${searchList('Search by number, status or feature', roadmap.map((r) => `<div class="tile"><div class="split title"><h3>${r.id}. ${E(r.name)}</h3>${tag(r.status)}</div><p>${E(r.note)}</p></div>`).join(''))}</div>`,
  )
  searchBind()
}
function pickTool() {
  popup(
    'Choose a command',
    searchList(
      'Search commands',
      cfg.tools.map((t) => row('prefill', '/' + t.name + ' ', 'Terminal', '/' + t.name, t.help)).join(''),
    ),
  )
  searchBind()
}
function chooseModel() {
  const choices = [
    ['local', 'Local tools', 'Built-in commands only. No language model.'],
    ...(cfg.models.length
      ? [['auto', 'Auto routing', 'Allows fallback and comparison across configured providers.']]
      : []),
    ...cfg.models.map((n) => [n, n, 'Use only this model.']),
  ]
  popup(
    'Choose a model',
    choices
      .map(([k, label, txt]) => row('pickModel', k, 'Cpu', label, txt, model === k ? I('Check') : ''))
      .join('') + btn('models', 'Model setup', 'Settings'),
  )
}
function selectMode() {
  popup(
    'Mission mode',
    [
      ['Master', 'Workflow', 'Run a dependency graph with review points and transactional file writes.'],
      ['Verified', 'BadgeCheck', 'Check claims and numbers against attached sources.'],
      ['Fusion', 'Layers', 'Rank and synthesize answers from multiple configured models.'],
      ['Blueprint', 'ListChecks', 'Generate milestones and acceptance tests. Import tasks after review.'],
      ['Agent designer', 'Bot', 'Generate a specialist role with sample test cases.'],
      ['Evidence', 'BookOpen', 'Match model quotations to exact text in attached sources.'],
      ['Decision', 'GitCompareArrows', 'Score alternatives using benefit, effort and risk.'],
      ['Curriculum', 'Library', 'Create a learning path with exercises and exit criteria.'],
      ['Debate', 'MessagesSquare', 'Two proposals, cross-examination and a final synthesis.'],
      ['Agent', 'Bot', 'Run tools or let a configured model select them.'],
      ['Plan', 'ClipboardList', 'Create a checklist before starting.'],
      ['Workflow', 'Workflow', 'Chain slash commands, one per line. Stop on the first failure.'],
      ['Independent', 'GitBranch', 'Run up to 16 commands. Continue unrelated steps after a failure.'],
      ['Chat', 'MessageSquare', 'Conversation with the selected model.'],
      ['Vision', 'ScanEye', 'Send images to a vision-capable model.'],
      ['Council', 'Users', 'Ask three specialist roles and synthesize a response.'],
      ['Compare', 'GitCompareArrows', 'Compare up to four configured models. Requires Auto routing.'],
    ]
      .map(([k, i, s]) => row('useMode', k, i, k, s, mode === k ? I('Check') : ''))
      .join(''),
  )
}
function search() {
  let items =
    Object.keys(pages)
      .filter((k) => k !== 'job')
      .map((k) => row('go', k, pages[k][1], pages[k][0], 'Navigate'))
      .join('') +
    st.jobs.map(jobRow).join('') +
    st.files.map((f) => row('view', f.id, 'FileText', f.name, 'File')).join('') +
    st.memories.map((r) => row('memory', r.id, 'Brain', r.body, r.tag)).join('') +
    toolsRows()
  popup('Search workspace', searchList('Search pages, missions, memories, files and commands', items))
  searchBind()
}
function memoryForm(id, value = '') {
  let r = st.memories.find((m) => m.id === Number(id)) || { body: value, tag: 'fact', rank: 2 }
  popup(
    r.id ? 'Edit memory' : 'New memory',
    `<label>Note<textarea rows="5" id="body" maxlength="4000">${E(r.body)}</textarea></label>
 <div class="two"><label>Tag<input id="tag" value="${E(r.tag)}"></label><label>Priority (1–5)<input type="number" id="rank" min="1" max="5" value="${r.rank}"></label></div>
 <label>Expire after days (0 keeps this note)<input type="number" id="days" min="0" max="36500" value="${r.expires ? Math.ceil((r.expires - Date.now() / 1000) / 86400) : 0}"></label>
 ${txt('memorySource12', 'Source or reference', r.source || 'Manual note')}<label>Shared roles · empty means all roles<select multiple id="roles12">${Object.keys(
   st.roles,
 )
   .map((k) => `<option value="${E(k)}" ${r.agents?.includes(k) ? 'selected' : ''}>${E(k)}</option>`)
   .join('')}</select></label>
 ${btn('saveNote', 'Save memory', 'Save', 'primary', r.id || 0)}`,
  )
}
function roleForm(name = '', clone = false, body = null) {
  popup(
    clone ? 'Clone agent' : name ? 'Edit agent' : 'New agent',
    `<label>Agent name<input id="roleName" maxlength="48" value="${E(name + (clone ? ' copy' : ''))}" ${name && !clone ? 'readonly' : ''}></label>
 <label>Instructions<textarea id="roleBody" maxlength="4000" rows="6" placeholder="Describe this agent’s job, constraints and output.">${E(body ?? st.roles[name] ?? '')}</textarea></label>
 <small>New instructions take effect on future model calls.</small>${btn('saveRole', 'Save version', 'Check', 'primary')}`,
  )
}
const asSpec = (j) => ({
  prompt: j.prompt,
  model: j.model,
  mode: j.mode,
  files: j.files,
  agent: j.agent,
  parent: j.parent,
})
const spec = () => ({ prompt: draft, model, mode, agent, files: selected.map((f) => f.id), parent })
let scheduled
function scheduleForm(s) {
  scheduled = s || { prompt: '/brief', files: [], model: 'local', agent: 'Atlas', mode: 'Agent' }
  let dt = new Date(Date.now() + 3600000)
  popup(
    'Schedule a mission',
    `<label>Mission<textarea rows="4" id="scheduleText">${E(scheduled.prompt)}</textarea></label>
 <label>Start on this device<input type="datetime-local" id="when" value="${new Date(dt - dt.getTimezoneOffset() * 60000).toISOString().slice(0, 16)}"></label>
 <label>Repeat every (minutes, 0 runs once)<input type="number" min="0" id="period" value="1440"></label>
 <small>${E(scheduled.model)} · ${E(scheduled.mode)} · ${scheduled.files.length} pinned files. Direct web commands can contact enabled services on this schedule. Model calls can incur charges. The service must stay running.</small>
 ${btn('saveSchedule', 'Save schedule', 'CalendarClock', 'primary')}`,
  )
}
function dataBlob(str, type = 'application/octet-stream') {
  const bin = atob(str),
    bytes = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i)
  return new Blob([bytes], { type })
}
function download(blob, name) {
  const a = document.createElement('a')
  a.download = name.split('/').pop()
  a.href = URL.createObjectURL(blob)
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 30000)
}
function mediaUrl(blob) {
  let url = URL.createObjectURL(blob)
  savedUrls.push(url)
  return url
}
async function upload(files, attach) {
  if (!files.length) return
  if (attach && files.length + selected.length > 20) throw Error('Select up to 20 files.')
  for (let f of files) {
    if (f.size > 8388608) throw Error(f.name + ' exceeds 8 MiB.')
    let b64 = await new Promise((ok, fail) => {
      let r = new FileReader()
      r.onload = () => ok(r.result.split(',')[1])
      r.onerror = fail
      r.readAsDataURL(f)
    })
    let id = await api('save', { name: f.name, b64 })
    if (attach && !selected.some((a) => a.id === id)) selected.push({ id, name: f.name })
  }
  await refresh()
  if (attach) {
    repaintComposer()
    $('#prompt')?.focus()
  } else show('files')
  toast(files.length + ' file(s) added')
}
function browse(attach) {
  let f = document.createElement('input')
  f.type = 'file'
  f.multiple = true
  f.onchange = () => upload(Array.from(f.files), attach).catch(error)
  f.click()
}
async function capture(kind) {
  if (!navigator.mediaDevices) throw Error('Media capture unavailable in this browser.')
  camera = await navigator.mediaDevices[kind === 'screen' ? 'getDisplayMedia' : 'getUserMedia']({
    video: true,
    audio: false,
  })
  popup(
    'Capture one frame',
    '<video id="live" muted autoplay playsinline style="width:100%"></video>' +
      btn('snap', 'Save and attach', 'Camera', 'primary'),
  )
  $('#live').srcObject = camera
}
async function viewFile(id) {
  currentFile = id ? await api('file', { id }) : { name: '', mime: 'text/plain', b64: '' }
  let f = currentFile,
    blob = dataBlob(f.b64, f.mime),
    content = '',
    edit = false
  if (/^image\/(jpeg|png|gif|webp|avif)$/.test(f.mime))
    content = `<img style="max-width:100%;max-height:60vh" alt="Preview" src="${mediaUrl(blob)}">`
  else if (f.mime.startsWith('video/') || f.mime.startsWith('audio/'))
    content = `<video controls style="width:100%" src="${mediaUrl(blob)}"></video>`
  else if (blob.size <= 650000 && !(await blob.slice(0, 1000).text()).includes('\0')) {
    content = `<label>File name<input id="filename" value="${E(f.name)}" placeholder="notes/ideas.md" ${id ? 'readonly' : ''}></label><textarea aria-label="File content" spellcheck="false" class="editor" id="editor">${E(await blob.text())}</textarea>`
    edit = true
  } else content = '<p>Download to open this format or use a document tool.</p>'
  let actions =
    (edit ? btn('saveFile', 'Save', 'Save', 'primary') + btn('preview', 'Preview HTML', 'Eye') : '') +
    (id
      ? btn('download', 'Download', 'Download', 'btn', id) +
        btn('attach', 'Attach', 'Paperclip', 'btn', id) +
        btn('versions', 'History', 'History', 'btn', f.name)
      : '')
  popup(
    id ? 'File · ' + f.name : 'New file',
    content + '<div class="line">' + actions + '</div><div id="preview"></div>',
    true,
  )
}
function dictate() {
  if (mic) {
    mic.stop()
    return
  }
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!Speech) throw Error('Speech recognition is unavailable here. Try your device keyboard mic.')
  if (!get('micOk')) {
    if (!confirm('Your browser may process speech online. Start dictation?')) return
    set('micOk', '1')
  }
  mic = new Speech()
  mic.lang = get('lang') || 'en-US'
  mic.interimResults = true
  let prior = draft
  mic.onresult = (e) => {
    draft = (
      prior +
      ' ' +
      Array.from(e.results)
        .map((r) => r[0].transcript)
        .join(' ')
    ).trim()
    if ($('#prompt')) $('#prompt').value = draft
  }
  mic.onerror = (e) => toast('Microphone · ' + e.error)
  mic.onend = () => {
    mic = null
    window.audioLevel = 0
    repaintComposer()
  }
  mic.start()
  $('[data-act=voice]')?.classList.add('live')
  window.audioLevel = 0.7
}
function speak() {
  if (!window.speechSynthesis) throw Error('Speech playback is not supported here.')
  if (speechSynthesis.speaking) {
    speechSynthesis.cancel()
    return
  }
  let text = detail.answer
  for (let line of get('dictionary').split('\n')) {
    let [x, v] = line.split('=')
    if (x && v) text = text.replaceAll(x, v)
  }
  let utter = new SpeechSynthesisUtterance(text)
  utter.voice = speechSynthesis.getVoices().find((v) => v.name === get('voice')) || null
  utter.lang = utter.voice?.lang || get('lang') || 'en-US'
  utter.volume = get('quiet') === 'yes' ? 0.22 : 1
  speechSynthesis.speak(utter)
}
async function start(s) {
  if (busy) return
  if (!s.prompt.trim()) throw Error('Describe a mission first.')
  busy = true
  try {
    const packet = { ...s, requestId: crypto.randomUUID() }
    let id
    try {
      id = await api('run', packet)
    } catch (e) {
      if (e instanceof TypeError) return queue12(packet)
      throw e
    }
    draft = ''
    selected = []
    parent = 0
    await refresh()
    await openJob(id)
  } finally {
    busy = false
  }
}
function goHome(text, clear = false) {
  if (clear) {
    parent = 0
    selected = []
    mode = 'Agent'
  }
  draft = text
  close()
  show('home')
  let el = $('#prompt')
  el.focus()
  el.setSelectionRange(text.length, text.length)
}
async function update(op, x, k = page) {
  await api(op, x)
  close()
  await refresh()
  if (k === 'job' && focusId) await openJob(focusId)
  else show(k)
}
async function action(a, v = '') {
  let id = Number(v)
  if (a === 'close') return close()
  if (a.startsWith('os13')) return OS13.action(a.slice(4), v)
  if (a.startsWith('hub')) return hubAction(a.slice(3), v)
  if (a.startsWith('dive')) return diveAction(a, v)
  if (a === 'fixSteps') {
    const j = detail
    const lines = j.prompt
      .split('\n')
      .map((t) => t.trim())
      .filter(Boolean)
    const failed = j.issues.map((i) => lines[i]).join('\n')
    await action('editRun')
    goHome(failed)
    toast('Check dependencies before starting. Only incomplete steps are in this draft.')
    return
  }
  if (a === 'importDraft') {
    let d = detail.draft
    if (d.kind === 'role') {
      roleForm('', false, d.body)
      $('#roleName').value = d.name
      return
    }
    if (d.kind === 'board') {
      goHome('/track ' + d.tasks.map((s) => s.replace(/[;\n]/g, ',')).join('; '), true)
      return
    }
  }
  if (a === 'draftWorkflow') {
    draft = detail.answer
    mode = 'Workflow'
    show('home')
    return flowEditor(true)
  }
  if (a === 'addTask')
    return popup(
      'New task',
      '<label>Milestone<input id="taskTitle" maxlength="300"></label><label>Owner<input id="owner" value="Atlas"></label><div class="two"><label>Due date<input type="date" id="due"></label><label>Priority<input type="number" min="1" max="5" id="priority" value="3"></label></div><label>Depends on<select id="prior"><option value="0">No dependency</option>' +
        st.tasks
          .map((t) => '<option value="' + t.id + '">#' + t.id + ' ' + E(t.title) + '</option>')
          .join('') +
        '</select></label>' +
        btn('saveTask', 'Add task', 'Plus', 'primary'),
    )
  if (a === 'saveTask')
    return update('task', {
      title: $('#taskTitle').value,
      owner: $('#owner').value,
      due: $('#due').value,
      priority: $('#priority').value,
      prior: $('#prior').value,
    })
  if (['forwardTask', 'backTask', 'removeTask', 'taskPrompt'].includes(a)) {
    let task = st.tasks.find((t) => t.id === id)
    if (a === 'taskPrompt') {
      goHome(task.title, true)
      if (Object.hasOwn(st.roles, task.owner)) agent = task.owner
      return repaintComposer()
    }
    if (a === 'removeTask' && !confirm('Delete this task?')) return
    return update('move', {
      id,
      state:
        a === 'removeTask'
          ? 'remove'
          : a === 'backTask'
            ? 'todo'
            : task.state === 'active'
              ? 'done'
              : 'active',
    })
  }
  if (a === 'buildFlow') return flowEditor(mode === 'Workflow' && draft.startsWith('/'))
  if (a === 'discover') {
    let names = await api('discover')
    cfg = await api('config')
    settings()
    toast(names.length + ' Ollama models found on this device.')
    return
  }
  if (a === 'menu') {
    document.body.classList.toggle(innerWidth <= 860 ? 'showmenu' : 'closed')
    return
  }
  if (a === 'go') {
    close()
    filter = 'all'
    return show(v)
  }
  if (a === 'job') return openJob(id)
  if (a === 'new') {
    mic?.stop()
    agent = 'Atlas'
    return goHome('', true)
  }
  if (a === 'search') return search()
  if (a === 'projects') {
    popup(
      'Switch project',
      st.projects
        .map((o) => row('switch', o.id, 'Folder', o.name, 'Project #' + o.id, o.id === p ? I('Check') : ''))
        .join('') +
        '<label>New project<input id="projectName" placeholder="Project name" maxlength="60"></label>' +
        btn('createProject', 'Create project', 'Plus', 'primary'),
    )
    return
  }
  if (a === 'createProject' || a === 'switch') {
    VenomDive.close()
    releaseDive()
    flowDraft = null
    lastNotify = 0
    p = a === 'switch' ? id : await api('project', { name: $('#projectName').value })
    set('project', p)
    agent = 'Atlas'
    await refresh()
    return goHome('', true)
  }
  if (a === 'stop') {
    VenomDive.close()
    releaseDive()
    if (
      confirm(
        'Cancel all active and waiting missions in every project and disable every schedule? An in-flight operation may still finish.',
      )
    )
      await update('stop', {}, 'runs')
    return
  }
  if (a === 'alerts') {
    let list = st.jobs
      .filter((j) => ['waiting', 'failed', 'partial', 'blocked'].includes(j.status) || j.schedule)
      .slice(0, 15)
    return popup(
      'Notifications',
      list.map(jobRow).join('') || '<p>No approvals, errors or scheduled results yet.</p>',
    )
  }
  if (a === 'prefill') {
    if (['Workflow', 'Independent'].includes(mode) && draft.trim()) return goHome(draft.trim() + '\n' + v)
    mode = 'Agent'
    return goHome(v)
  }
  if (a === 'starter') {
    if (v === 'sample') return start({ prompt: '/sample', model: 'local' })
    if (v === 'plan') return goHome('/plan ', true)
    goHome('/summarize', true)
    return action('add')
  }
  if (a === 'mode') return selectMode()
  if (a === 'model') return chooseModel()
  if (a === 'pickModel') {
    model = v
    set('model', v)
    close()
    if (
      (model === 'local' &&
        !['Agent', 'Workflow', 'Independent', 'Master', 'Verified', 'Plan'].includes(mode)) ||
      (mode === 'Compare' && model !== 'auto')
    )
      mode = 'Agent'
    if (page === 'dive') {
      updateDiveModel()
      return
    }
    if (page !== 'home') goHome(draft)
    else show('home')
    return
  }
  if (a === 'useMode') {
    if (['Compare', 'Fusion'].includes(v) && cfg.models.length < 2) {
      toast('Configure at least two models in Settings to compare.')
      return
    }
    if (
      !['Workflow', 'Independent', 'Master', 'Verified', 'Plan', 'Agent'].includes(v) &&
      !cfg.models.length
    ) {
      chooseModel()
      return
    }
    mode = v
    if (v === 'Master' && !draft) draft = pack(initialPlan)
    close()
    repaintComposer()
    if (['Compare', 'Fusion'].includes(mode)) {
      model = 'auto'
      repaintComposer()
    }
    if (
      (mode === 'Compare' && cfg.models.length < 2) ||
      (!['Agent', 'Workflow', 'Independent', 'Master', 'Verified', 'Plan'].includes(mode) &&
        model === 'local')
    )
      chooseModel()
    return
  }
  if (a === 'submit') {
    mic?.stop()
    return start(spec())
  }
  if (a === 'remove') {
    selected = selected.filter((f) => f.id !== id)
    return repaintComposer()
  }
  if (a === 'unparent') {
    parent = 0
    return repaintComposer()
  }
  if (a === 'add')
    return popup(
      'Add to mission',
      row('uploadHere', '', 'Upload', 'Upload files', 'Add attachments to this project') +
        row('chooseFiles', '', 'Folder', 'Project files', 'Reuse an existing file') +
        row('chooseAgent', '', 'Bot', 'Choose agent', agent) +
        row('commands', '', 'Terminal', 'Commands', 'Browse built-in tools') +
        row('buildFlow', '', 'Workflow', 'Workflow builder', 'Arrange commands visually') +
        row('scheduleHere', '', 'CalendarClock', 'Schedule', 'Set a start time or repeat interval') +
        row('record', '', 'AudioLines', 'Voice memo', 'Record audio locally with a live waveform') +
        row('cam', '', 'Camera', 'Camera', 'Capture a still image') +
        row('screen', '', 'MonitorUp', 'Share screen', 'Capture one screen or window frame'),
    )
  if (a === 'record') return recordAudio()
  if (a === 'finishAudio') {
    if (stopAudio) stopAudio(true)
    return
  }
  if (a === 'voice') return dictate()
  if (a === 'speak') return speak()
  if (a === 'voiceSettings') {
    set('lang', $('#lang').value)
    set('voice', $('#voiceChoice').value)
    set('dictionary', $('#dictionary').value)
    set('quiet', $('#quiet').checked ? 'yes' : 'no')
    return toast('Voice options saved')
  }
  if (a === 'cam' || a === 'screen') return capture(a)
  if (a === 'snap') {
    const cv = document.createElement('canvas'),
      video = $('#live')
    cv.width = video.videoWidth
    cv.height = video.videoHeight
    if (!cv.width) throw Error('Wait for the camera to start.')
    cv.getContext('2d').drawImage(video, 0, 0)
    const blob = await new Promise((resolve) => cv.toBlob(resolve, 'image/jpeg', 0.88))
    close()
    return upload([new File([blob], 'capture-' + Date.now() + '.jpg', { type: 'image/jpeg' })], true)
  }
  if (a === 'commands') return pickTool()
  if (a === 'chooseAgent')
    return popup(
      'Specialists',
      Object.entries(st.roles)
        .map(([n, b]) => row('useAgent', n, 'Bot', n, b))
        .join(''),
    )
  if (a === 'useAgent') {
    if (page === 'agents') mode = 'Agent'
    agent = v
    goHome(draft)
    if (model === 'local') toast('Connect a language model to use specialist instructions.')
    return
  }
  if (a === 'filter') {
    filter = v
    return runs()
  }
  if (a === 'control') return update('control', { id: detail.id, cmd: v })
  if (a === 'pin') return update('pin', { id: detail.id })
  if (a === 'rerun') return start(asSpec(detail))
  if (a === 'editRun' || a === 'follow') {
    const j = detail
    selected = await Promise.all(
      j.files.map(async (id) => ({ id, name: st.files.find((f) => f.id === id)?.name || 'Version #' + id })),
    )
    agent = j.agent
    mode = j.mode === 'Guide' ? 'Chat' : j.mode
    model = j.model
    parent = a === 'follow' ? j.id : j.parent
    return goHome(a === 'follow' ? '' : j.prompt)
  }
  if (a === 'rate')
    return popup(
      'Rate this result',
      '<label>Score (1–5)<input type="number" min="1" max="5" id="rating" value="5"></label><label>What would improve it?<textarea id="feedback" rows="4"></textarea></label>' +
        btn('saveRating', 'Save', 'Check', 'primary'),
    )
  if (a === 'saveRating')
    return update('rate', {
      id: detail.id,
      rating: Math.min(5, Math.max(1, Number($('#rating').value))),
      feedback: $('#feedback').value,
    })
  if (a === 'copy') {
    await navigator.clipboard.writeText(detail.answer)
    return toast('Result copied')
  }
  if (a === 'tofile') {
    await api('save', { name: 'Runs/' + detail.id + '/result.md', text: detail.answer })
    await refresh()
    show('files')
    return
  }
  if (a === 'log')
    return download(new Blob([JSON.stringify(detail, null, 2)]), 'mission-' + detail.id + '.json')
  if (a === 'scheduleRun') return scheduleForm(asSpec(detail))
  if (a === 'scheduleHere') return scheduleForm(spec())
  if (a === 'schedule') return scheduleForm()
  if (a === 'saveSchedule')
    return update(
      'schedule',
      {
        spec: { ...scheduled, prompt: $('#scheduleText').value },
        due: new Date($('#when').value).getTime() / 1000,
        period: Number($('#period').value) * 60,
      },
      'automations',
    )
  if (a === 'runNow') return start(st.schedules.find((s) => s.id === id).spec)
  if (a === 'toggle') return update(a, { id })
  if (a === 'forgetSchedule' || a === 'forget' || a === 'trash') {
    if (confirm(a === 'trash' ? 'Move this file to deleted files?' : 'Delete this entry?'))
      return update(a, { id })
    return
  }
  if (a === 'memory') return memoryForm(id)
  if (a === 'saveMemory') return memoryForm(0, detail.answer.slice(0, 4000))
  if (a === 'saveNote')
    return update('remember', {
      id,
      body: $('#body').value,
      tag: $('#tag').value,
      rank: $('#rank').value,
      days: $('#days').value,
      source: val('memorySource12'),
      agents: Array.from($('#roles12').selectedOptions, (x) => x.value),
    })
  if (a === 'graph') return graphView()
  if (a === 'role' || a === 'clone') return roleForm(v, a === 'clone')
  if (a === 'saveRole') return update('role', { name: $('#roleName').value, body: $('#roleBody').value })
  if (a === 'roleHistory')
    return popup(
      'Versions',
      st.versions
        .filter((r) => r.name === v)
        .map((r) => row('revision', r.id, 'History', r.name + ' #' + r.id, fmt(r.ts)))
        .join(''),
    )
  if (a === 'revision') {
    let r = await api('roleRevision', { id })
    return roleForm(r.name, false, r.body)
  }
  if (a === 'upload' || a === 'uploadHere') {
    close()
    return browse(a === 'uploadHere')
  }
  if (a === 'chooseFiles')
    return popup(
      'Project files',
      st.files.map((f) => row('attach', f.id, 'Paperclip', f.name, size(f.bytes))).join('') ||
        btn('uploadHere', 'Upload files', 'Upload'),
    )
  if (a === 'attach') {
    let f = st.files.find((r) => r.id === id) || (await api('file', { id }))
    if (!selected.some((x) => x.id === id)) selected.push({ name: f.name, id })
    return goHome(draft)
  }
  if (a === 'newFile' || a === 'view') return viewFile(id)
  if (a === 'saveFile')
    return update(
      'save',
      { id: currentFile.id || 0, name: $('#filename').value, text: $('#editor').value },
      'files',
    )
  if (a === 'preview') {
    let iframe = document.createElement('iframe')
    iframe.className = 'preview'
    iframe.setAttribute('sandbox', '')
    iframe.srcdoc =
      '<meta http-equiv="Content-Security-Policy" content="default-src ' +
      String.fromCharCode(39) +
      'none' +
      String.fromCharCode(39) +
      '; style-src ' +
      String.fromCharCode(39) +
      'unsafe-inline' +
      String.fromCharCode(39) +
      '; img-src data:;">' +
      $('#editor').value
    $('#preview').replaceChildren(iframe)
    iframe.scrollIntoView()
    return
  }
  if (a === 'download') {
    let f = await api('file', { id })
    return download(dataBlob(f.b64), f.name)
  }
  if (a === 'archive') return download(dataBlob(await api('archive'), 'application/zip'), 'project-files.zip')
  if (a === 'versions') {
    let history = await api('history', { name: v })
    return popup(
      'History · ' + v,
      history
        .map(
          (f, k) =>
            `<div class="line"><div class="fill">#${f.id} · ${fmt(f.ts)}<br><small>${f.deleted ? 'Removed' : size(f.bytes)}</small></div>${f.deleted ? '' : icon('view', 'Open', 'Eye', f.id) + icon('attach', 'Attach version', 'Paperclip', f.id) + (k ? btn('restore', 'Restore', 'Undo2', 'chip', f.id) : '')}</div>`,
        )
        .join(''),
    )
  }
  if (a === 'trashList')
    return popup(
      'Deleted files',
      (await api('deleted'))
        .map((f) => row('versions', f.name, 'History', f.name, 'Select a version to restore'))
        .join('') || '<p>No deleted files.</p>',
    )
  if (a === 'restore') return update('restore', { id }, 'files')
  if (a === 'models') {
    sub = 'Models'
    close()
    return show('settings')
  }
  if (a === 'tab') {
    sub = v
    return settings()
  }
  if (a === 'accent') {
    accent = v
    set('accent', v)
    document.documentElement.style.setProperty('--mint', v)
    return settings()
  }
  if (a === 'findTag') {
    $('#find').value = v
    $('#find').oninput()
    return
  }
  if (a === 'notifications') {
    if (!('Notification' in window)) throw Error('Browser notifications unavailable.')
    let enabled = get('notifications') !== 'yes' && (await Notification.requestPermission()) === 'granted'
    set('notifications', enabled ? 'yes' : 'no')
    settings()
    return
  }
  if (a === 'unlock') {
    location.hash = $('#key').value.split('#').pop().trim()
    location.reload()
    return
  }
}
document.addEventListener('click', (e) => {
  const el = e.target.closest('[data-act]')
  if (!el) return
  action(el.dataset.act, el.dataset.v || '').catch(error)
})
document.addEventListener('keydown', (e) => {
  if (e.altKey && !e.shiftKey && !e.repeat && e.key.toLowerCase() === 'v' && st && !modal.open) {
    e.preventDefault()
    action('diveToggle').catch(error)
    return
  }
  if (e.target.closest?.('[data-venom-dive]')) return
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    search()
  }
  if (e.altKey && e.key.toLowerCase() === 'n') {
    e.preventDefault()
    action('new')
  }
  if (e.key === 'Escape') document.body.classList.remove('showmenu')
  if (e.key === '/' && !modal.open && !e.target.closest('textarea,input,select')) {
    e.preventDefault()
    pickTool()
  }
})
document.addEventListener('dragover', (e) => e.preventDefault())
document.addEventListener('drop', (e) => {
  e.preventDefault()
  if (e.dataTransfer.files.length && !modal.open) {
    const files = Array.from(e.dataTransfer.files)
    if (page === 'home' || page === 'files') upload(files, page === 'home').catch(error)
    else
      popup(
        'Add dropped files',
        hint(files.map((x) => x.name).join(', ')) +
          '<button id="drop12" class="primary">Add to project</button>',
      )
    if ($('#drop12'))
      $('#drop12').onclick = () => {
        close()
        upload(files, false).catch(error)
      }
  }
})
async function poll() {
  if (!cfg || !st) return
  try {
    let k = page,
      id = focusId
    if (k === 'job' && detail && ['queued', 'running', 'waiting', 'paused'].includes(detail.status)) {
      const r = await api('job', { id })
      if (id === focusId && page === 'job' && JSON.stringify(r) !== lastJobRender) {
        detail = r
        lastJobRender = JSON.stringify(r)
        renderJob()
      }
    }
    await refresh()
    localTick12()
    if (!modal.open) {
      if (!VenomDive.active() && !document.activeElement?.closest('#side,#top')) shell()
      if (
        !VenomDive.active() &&
        k === 'runs' &&
        page === k &&
        !$('#find')?.value &&
        document.activeElement !== $('#find')
      )
        runs()
    }
  } catch (e) {
    if ($('#top .status')) $('#top .status').textContent = 'Disconnected'
  } finally {
    setTimeout(poll, savePower || document.hidden ? 7000 : page === 'job' || page === 'runs' ? 1200 : 4000)
  }
}
async function boot() {
  document.documentElement.style.setProperty('--mint', accent)
  try {
    p = 1
    cfg = await api('config')
    let saved = Number(launchOptions.get('workspace') || get('project'))
    if (saved > 1) p = saved
    try {
      await refresh()
    } catch {
      p = 1
      await refresh()
    }
    if (!['local', 'auto', ...cfg.models].includes(model) || !cfg.models.length) model = 'local'
    if (!get('model') && cfg.models.length) model = cfg.models[0]
    const where = launchOptions
    if(!where.has("tour") || !st.temporary) OS13.boot()
    else {
      document.body.classList.add('closed')
      model = 'local'
      mode = 'Agent'
    }

    show(
      studioTab
        ? 'hub'
        : where.has('dive')
          ? 'dive'
          : where.has('os') || (!where.has('tour') && get('launchOS') === 'yes')
            ? 'os'
            : 'home',
    )
    if (where.has('dive')) toggleDive()
    localTick12()
    setTimeout(poll, 900)
  } catch (e) {
    $('#boot').outerHTML =
      `<p>${E(e.message)}</p><input id="key" type="password" aria-label="Private launch link" placeholder="Paste your private launch link">${btn('unlock', 'Connect', 'KeyRound', 'primary')}`
  }
}
boot()
function flowEditor(existing = false) {
  let list = existing
    ? draft.split('\n').map((x) => x.trim().replace(/^\//, ''))
    : ['brief', 'report {{last}}']
  const draw = () => {
    popup(
      'Workflow builder',
      '<p>Drag steps or use the arrows to reorder. Use <code>{{last}}</code> for the previous output. You can review and attach files before running.</p><div id="pipe" class="pipeline">' +
        list
          .map((s, n) => {
            let [name, ...args] = s.split(' ')
            return `<div class="step flex" draggable="true" data-index="${n}"><select aria-label="Step ${n + 1}">${cfg.tools.map((t) => `<option value="${t.name}" ${t.name === name ? 'selected' : ''}>/${t.name}</option>`).join('')}</select><input aria-label="Arguments ${n + 1}" placeholder="Arguments" value="${E(args.join(' '))}">${icon('moveUp', 'Move up', 'ArrowUp', n) + icon('moveDown', 'Move down', 'ArrowDown', n) + icon('deleteStep', 'Remove', 'X', n)}</div>`
          })
          .join('') +
        '</div><div class="line">' +
        btn('moreStep', 'Add step', 'Plus') +
        btn('loadFlow', 'Use workflow', 'ArrowRight', 'primary') +
        '</div>',
      true,
    )
    let read = () =>
      (list = $$('.step').map((el) =>
        (el.querySelector('select').value + ' ' + el.querySelector('input').value).trim(),
      ))
    function move(i, j) {
      read()
      if (j >= 0 && j < list.length) {
        list.splice(j, 0, list.splice(i, 1)[0])
        draw()
      }
    }
    for (let el of $$('.step')) {
      let n = Number(el.dataset.index)
      el.ondragstart = (e) => e.dataTransfer.setData('text/plain', n)
      el.ondragover = (e) => e.preventDefault()
      el.ondrop = (e) => {
        e.preventDefault()
        let i = Number(e.dataTransfer.getData('text/plain'))
        if (Number.isInteger(i) && i >= 0 && i < list.length) move(i, n)
      }
    }
    for (let el of $$('#modal button[data-act]:not([data-act=close])')) {
      el.onclick = (e) => {
        e.stopPropagation()
        let n = Number(el.dataset.v)
        read()
        switch (el.dataset.act) {
          case 'moveUp':
            return move(n, n - 1)
          case 'moveDown':
            return move(n, n + 1)
          case 'deleteStep':
            if (list.length > 1) list.splice(n, 1)
            break
          case 'moreStep':
            if (list.length < 16) list.push('summarize {{last}}')
            break
          case 'loadFlow':
            mode = 'Workflow'
            return goHome(list.map((s) => '/' + s).join('\n'))
        }
        draw()
      }
    }
  }
  draw()
}
function board() {
  const n = st.tasks.length,
    done = st.tasks.filter((t) => t.state === 'done').length
  pageHead(
    'Task board',
    n
      ? done + ' of ' + n + ' complete · Dependencies are enforced.'
      : 'Track milestones, assignments and due dates.',
    btn('prefill', 'Link milestones', 'GitBranch', 'btn', '/track ') +
      btn('addTask', 'New task', 'Plus', 'primary'),
    n
      ? `<div class="meter"><i style="width:${(done / n) * 100}%"></i></div><div class="board">${[
          'todo',
          'active',
          'done',
        ]
          .map(
            (k, i) =>
              `<div><div class="cap">${['To do', 'In progress', 'Complete'][i]}</div>${
                st.tasks
                  .filter((t) => t.state === k)
                  .sort((a, b) => b.priority - a.priority)
                  .map(
                    (t) => `<div class="tile">
 <div class="mute small">#${t.id} · Priority ${t.priority}</div><h3>${E(t.title)}</h3><p>${E(t.owner)} ${E(t.due)}</p>
 ${t.blocked ? `<span class="tag waiting">Waiting for #${t.prior}</span>` : ''}<div class="actions">
 ${k !== 'todo' ? icon('backTask', 'Return to queue', 'Undo2', t.id) : ''}
 ${!t.blocked && k !== 'done' ? btn('forwardTask', i ? 'Complete' : 'Start', i ? 'Check' : 'Play', 'chip', t.id) : ''}
 ${icon('taskPrompt', 'Draft a mission', 'ArrowUpRight', t.id) + icon('removeTask', 'Delete', 'Trash2', t.id)}</div></div>`,
                  )
                  .join('') || '<small>Empty</small>'
              }</div>`,
          )
          .join('')}</div>`
      : empty(
          'ListChecks',
          'Create a milestone',
          'You can link a series of tasks with /track Research; Prototype; Test; Deliver.',
          btn('addTask', 'Add a task', 'Plus'),
        ),
  )
}
function graphView() {
  let notes = st.memories.slice(0, 55)
  if (!notes.length) return toast('Add memories to your project first.')
  popup(
    'Memory connections',
    '<p>Drag to rotate. Select a point to read a memory. Lines represent words shared by two notes.</p><canvas id="graphCanvas" width="740" height="440" style="width:100%;touch-action:none;cursor:grab"></canvas><div class="tile wrap" id="graphNote">Select a point.</div>',
    true,
  )
  const cv = $('#graphCanvas'),
    ctx = cv.getContext('2d')
  let angle = 0,
    prev = null,
    nodes = []
  let sets = notes.map((n) => new Set(n.body.toLowerCase().match(/[\p{L}\d]{4,}/gu) || []))
  function draw() {
    ctx.clearRect(0, 0, 740, 440)
    nodes = notes.map((n, i) => {
      let h = ((i + 0.5) * 2) / notes.length - 1,
        r = Math.sqrt(1 - h * h),
        a = angle + i * 2.4
      return { i, x: 345 + 246 * r * Math.sin(a), y: 220 + 188 * h, z: r * Math.cos(a) }
    })
    ctx.strokeStyle = accent + '4a'
    for (let a of nodes)
      for (let b of nodes)
        if (a.i < b.i && [...sets[a.i]].some((w) => sets[b.i].has(w))) {
          ctx.beginPath()
          ctx.moveTo(a.x, a.y)
          ctx.lineTo(b.x, b.y)
          ctx.stroke()
        }
    for (let n of nodes.sort((a, b) => a.z - b.z)) {
      ctx.globalAlpha = 0.68 + 0.3 * n.z
      ctx.fillStyle = accent
      ctx.beginPath()
      ctx.arc(n.x, n.y, 9 + 4 * n.z, 0, Math.PI * 2)
      ctx.fill()
      ctx.fillStyle = '#e7f3ff'
      ctx.font = '14px Inter'
      ctx.fillText('#' + notes[n.i].id + ' ' + notes[n.i].tag.slice(0, 9), n.x + 16, n.y + 4)
    }
    ctx.globalAlpha = 1
  }
  cv.onpointerdown = (e) => {
    prev = e.clientX
    cv.setPointerCapture(e.pointerId)
  }
  cv.onpointermove = (e) => {
    if (prev !== null) {
      angle += (e.clientX - prev) * 0.009
      prev = e.clientX
      draw()
    }
  }
  cv.onpointerup = (e) => {
    prev = null
    let r = cv.getBoundingClientRect(),
      x = ((e.clientX - r.left) * 740) / r.width,
      y = ((e.clientY - r.top) * 440) / r.height
    let n = nodes.findLast((n) => Math.hypot(x - n.x, y - n.y) < 25)
    if (n) $('#graphNote').textContent = notes[n.i].body
  }
  draw()
}
let stopAudio = null
async function recordAudio() {
  if (!navigator.mediaDevices || !window.MediaRecorder || !window.AudioContext)
    throw Error('Audio recording is unavailable here.')
  let stream = await navigator.mediaDevices.getUserMedia({
    audio: { noiseSuppression: true, echoCancellation: true },
  })
  if (!modal.open) {
    stream.getTracks().forEach((t) => t.stop())
    return
  }
  let audio, rec
  try {
    audio = new AudioContext()
    rec = new MediaRecorder(stream, { audioBitsPerSecond: 64000 })
  } catch (e) {
    stream.getTracks().forEach((t) => t.stop())
    audio?.close()
    throw e
  }
  let analyzer = audio.createAnalyser()
  audio.createMediaStreamSource(stream).connect(analyzer)
  analyzer.fftSize = 1024
  let arr = new Uint8Array(analyzer.fftSize),
    parts = [],
    keep = false,
    started = performance.now(),
    size = 0
  popup(
    'Voice memo',
    '<canvas id="meter" width="800" height="180"></canvas><div class="split"><span class="mic-note" id="elapsed"></span><small>5 min limit</small></div><p>Records on this device. Close to discard. Use /transcribe with the optional speech model for text.</p>' +
      btn('finishAudio', 'Stop and attach', 'Square', 'primary'),
  )
  const cv = $('#meter'),
    g = cv.getContext('2d')
  stopAudio = (save) => {
    keep = save
    stopAudio = null
    if (rec.state !== 'inactive') rec.stop()
    stream.getTracks().forEach((t) => t.stop())
    audio.close()
    window.audioLevel = 0
  }
  rec.ondataavailable = (e) => {
    parts.push(e.data)
    size += e.data.size
    if (size > 7400000 && stopAudio) stopAudio(true)
  }
  rec.onstop = () => {
    if (!keep) return
    let ext = rec.mimeType.includes('mp4') ? 'm4a' : rec.mimeType.includes('ogg') ? 'ogg' : 'webm'
    close()
    upload([new File(parts, 'memo-' + Date.now() + '.' + ext, { type: rec.mimeType })], true).catch(error)
  }
  rec.start(500)
  function paint() {
    if (!stopAudio) return
    if (!cv.isConnected || !modal.open) {
      stopAudio(false)
      return
    }
    let seconds = Math.floor((performance.now() - started) / 1000)
    if (seconds >= 300) {
      stopAudio(true)
      return
    }
    $('#elapsed').textContent = 'Recording · ' + seconds + ' s'
    analyzer.getByteTimeDomainData(arr)
    g.clearRect(0, 0, 800, 180)
    g.beginPath()
    g.lineWidth = 3
    g.strokeStyle = accent
    let level = 0
    arr.forEach((n, i) => {
      let a = (n - 128) / 128
      level += Math.abs(a)
      g.lineTo((i * 800) / arr.length, 90 + 160 * a)
    })
    g.stroke()
    window.audioLevel = Math.min(1, (level * 7) / arr.length)
    requestAnimationFrame(paint)
  }
  paint()
}
