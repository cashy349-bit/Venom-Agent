'use strict'
const work = (op, extra = {}) => api('studio', { op, ...extra }),
  pack = (x) => JSON.stringify(x, null, 2)
const modules = {
  Overview: 'LayoutDashboard',
  Master: 'Workflow',
  Quality: 'BadgeCheck',
  Code: 'CodeXml',
  Media: 'Palette',
  Knowledge: 'Brain',
  Devices: 'Monitor',
  Canvas: 'Network',
  Workspace: 'Layers',
  Privacy: 'ShieldCheck',
}
const studioTab = new URLSearchParams(location.search).get('studio')
let section = Object.hasOwn(modules, studioTab) ? studioTab : 'Overview',
  data12,
  hubVersion = 0,
  lastActivity = Date.now(),
  lastNotify = 0,
  roomTimer,
  editorTimer,
  dockWindow = null,
  flowDraft,
  saveName = '',
  lockTimer
const initialPlan = {
  steps: [
    { id: 'total', tool: 'calc', input: '42 * 7', priority: 3, must: '294' },
    { id: 'cases', tool: 'calc', input: '{{index}} * 7', repeat: 3, after: ['total'] },
    {
      id: 'save',
      tool: 'write',
      input: 'Reports/review.txt\nTotal\n{{total}}\nCases\n{{cases}}',
      when: { step: 'total', contains: '294' },
      priority: 7,
      checkpoint: true,
    },
  ],
}
const lookupFeature = ['verify', 'lookup', 'reportdata', 'solve', 'decide', 'forecast']
const authorTools = [
  'qa',
  'testgen',
  'buildfix',
  'deps',
  'changes',
  'develop',
  'query',
  'audit',
  'regression',
  'map',
]
const mediaTools = [
  'storyboard',
  'brand',
  'palette',
  'thumbnail',
  'cutout',
  'scan',
  'scenes',
  'captions',
  'infographic',
  'regression',
  'visualdiff',
  'ocr',
]
const sampleCommands = {
  storyboard: 'Nyx | Wide city at night | Walk left through neon rain | Close-up reveal',
  brand: 'Venom',
  verify: 'Software subscriptions cost 499.',
  reportdata: 'sum amount by category',
  solve:
    '{"budget":9,"items":[{"name":"Website","cost":7,"value":8},{"name":"Art","cost":3,"value":4},{"name":"Tests","cost":2,"value":5}]}',
  decide:
    '[{"name":"Release","chance":0.8,"gain":15,"loss":10},{"name":"Wait","chance":0.95,"gain":8,"loss":3}]',
  forecast: '10',
  infographic: 'Expenses by category',
  thumbnail: 'LAUNCH DAY',
  regression: '1',
  stock: 'https://example.com/product in stock',
  query: 'sum amount by category',
  cart: '{"items":[{"name":"Desk","price":500,"qty":1}],"codes":[{"code":"15OFF","percent":15},{"code":"WELCOME","flat":120}]}',
}
const hb = (s, label, ic = '', v = '', pri = false) => btn('hub' + s, label, ic, pri ? 'primary' : 'btn', v)
const line12 = (...x) => '<div class="line">' + x.join('') + '</div>'
const tile = (title, ico, body, wide = false) =>
  `<article class="tile stack hubTile${wide ? ' hubWide' : ''}"><h3>${I(ico)}${E(title)}</h3>${body}</article>`
const hint = (s) => `<p>${E(s)}</p>`
const txt = (id, label, value = '', kind = 'text', attr = '') =>
  `<label>${E(label)}<input id="${id}" type="${kind}" value="${E(value)}" ${attr}></label>`
const area = (id, label, value = '', rows = 5) =>
  `<label>${E(label)}<textarea id="${id}" class="mono12" rows="${rows}" spellcheck="false">${E(value)}</textarea></label>`
const opts = (arr, v = '') =>
  arr.map((x) => `<option${v === x ? ' selected' : ''} value="${E(x)}">${E(x)}</option>`).join('')
const val = (id) => $('#' + id)?.value || ''
const readable = (x) => (typeof x === 'string' ? x : pack(x))
const report12 = (title, value, more = '') =>
  popup(title, `<pre class="code12">${E(readable(value))}</pre>${more}`, true)
const selectFiles = () =>
  `<label>Project files<select multiple size="4" id="hubFiles">${st.files.map((f) => `<option value="${f.id}">${E(f.name)}</option>`).join('')}</select></label>`
const chooseIds = () => Array.from($('#hubFiles')?.selectedOptions || [], (x) => Number(x.value))
const toolCards = (names) =>
  `<div class="tool12">${names
    .map((n) => cfg.tools.find((o) => o.name === n))
    .filter(Boolean)
    .map((o) => row('hubCommand', o.name, 'ArrowUpRight', '/' + o.name, o.help))
    .join('')}</div>`
const toggles = (items, values, group) =>
  `<div class="checks12">${items.map((x) => `<label><input type="checkbox" name="${group}" value="${E(x)}" ${values.includes(x) ? 'checked' : ''}>${E(x)}</label>`).join('')}</div>`
const checked = (group) => $$(`input[name="${group}"]:checked`).map((el) => el.value)
const bullet = (title, text) => `<div class="fact12"><b>${E(title)}</b><small>${E(text)}</small></div>`
const tags12 = (arr) => arr.map((x) => `<span class="tag">${E(x)}</span>`).join('')
const parseList = (id) =>
  val(id)
    .split(/\n|,/)
    .map((x) => x.trim())
    .filter(Boolean)
function missionStrip(jobs) {
  const types = {
    done: '#69edb7',
    failed: '#ff9286',
    partial: '#fac28a',
    blocked: '#c7a1ff',
    running: '#77b6ff',
    waiting: '#f9c864',
  }
  if (!jobs.length)
    return `<div class="missionEmpty">${I('Radar')}<div><b>No activity yet</b><small>Try the three-step sample in Master.</small></div></div>`
  return `<div class="stripe12">${jobs
    .slice(0, 24)
    .reverse()
    .map(
      (j) =>
        `<button style="--bar12:${types[j.status] || '#657891'}" title="Mission ${j.id} · ${E(j.status)}" data-act="job" data-v="${j.id}"><b>${j.id}</b></button>`,
    )
    .join('')}</div>`
}
function tree12(tasks, prior = 0, depth = 0) {
  if (depth > 18) return hint('Open Task board for deeper levels.')
  return tasks
    .filter((t) => Number(t.prior || 0) === prior)
    .map((t) => {
      const children = tasks.some((y) => y.prior === t.id)
      return `<details class="tree12" open><summary>${I(children ? 'GitBranch' : 'CircleCheck')}<span>${E(t.title)}</span>${tag(t.state)}</summary><div>${line12(hint(t.owner + ' · Priority ' + t.priority), btn('go', 'Open board', 'ListChecks', 'chip', 'board'))}${tree12(tasks, t.id, depth + 1)}</div></details>`
    })
    .join('')
}
function dashboard12(d) {
  const enabled = (name) => d.settings.widgets.includes(name)
  let running = d.jobs.filter((j) => ['running', 'queued', 'waiting'].includes(j.status))
  const total = d.jobs.length,
    done = d.jobs.filter((j) => j.status === 'done').length
  const score = d.summary.health
  return (
    (enabled('Overview')
      ? `<div class="hubHero hubWide">
 <div><small>${I('Activity')} PROJECT HEALTH</small><h2>${E(st.projects.find((v) => v.id === p)?.name)}</h2><p>${E(d.summary.text.split('\n')[0])}</p>
 ${line12(hb('Tab', 'New workflow', 'Plus', 'Master', true), hb('Wheel', 'Commands', 'Command'))}</div>
 <div class="pulse12" title="Average of available task completion, mission success and note health percentages"><svg viewBox="0 0 160 160"><circle cx="80" cy="80" r="68"/><circle cx="80" cy="80" r="68" stroke-dasharray="${4.273 * (score || 0)} 428"/></svg><div>${score ?? '–'}<small>HEALTH</small></div></div></div>`
      : '') +
    (enabled('Missions')
      ? tile(
          'Recent activity',
          'Activity',
          `<div id="hLive">${missionStrip(d.jobs)}${line12(tags12([total + ' recent', done + ' done', running.length + ' active']))}</div>` +
            line12(
              btn('go', 'View activity', 'ArrowRight', 'btn', 'runs'),
              hb('Terminal', 'Terminal', 'Terminal'),
            ),
        )
      : '') +
    (enabled('Tasks')
      ? tile(
          'Dependencies',
          'GitBranch',
          `<div class="treeBox">${tree12(st.tasks) || hint('Build a task tree by creating a project from a template.')}</div>` +
            line12(
              btn('go', 'Task board', 'ListChecks', 'btn', 'board'),
              hb('Tab', 'Templates', 'Layers', 'Workspace'),
            ),
        )
      : '') +
    (enabled('Recommendations')
      ? tile(
          'Automation candidates',
          'Lightbulb',
          d.recommendations
            .map((x) => row('prefill', x.task, 'History', x.task, x.n + ' completed runs'))
            .join('') || hint('Repeat a mission and it will appear here for review.'),
        )
      : '') +
    tile(
      'Dashboard layout',
      'SlidersHorizontal',
      toggles(['Overview', 'Missions', 'Tasks', 'Recommendations'], d.settings.widgets, 'widgets') +
        line12(hb('Widgets', 'Save layout', 'Save'), hb('Pop', 'Detach panel', 'PanelRight')),
    )
  )
}
function master12(d) {
  return (
    tile(
      'Mission designer',
      'Workflow',
      hint(
        'Run the sample locally. Review the dry run to see execution order, approvals, estimated time and file changes.',
      ) +
        area('flow12', 'Workflow JSON', flowDraft || pack(initialPlan), 15) +
        line12(
          hb('Dry', 'Dry run', 'Eye'),
          hb('Load', 'Reset sample', 'RotateCcw'),
          hb('Execute', 'Run mission', 'Play', '', true),
        ),
      true,
    ) +
    tile(
      'Execution limits',
      'Timer',
      txt('due12', 'Deadline on this device', '', 'datetime-local') +
        txt('seconds12', 'Timeout in seconds · 0 disables', 180, 'number', 'min="0" max="86400"') +
        txt('needs12', 'Required mission IDs, comma separated') +
        `<label>Model for ask steps<select id="route12">${opts(['local', ...(cfg.models.length ? ['auto', ...cfg.models] : [])], model)}</select></label>`,
    ) +
    tile(
      'Dispatch queue',
      'ListChecks',
      d.queue
        .slice(0, 7)
        .map((x) =>
          row(
            'job',
            x.j,
            'Terminal',
            '#' + x.j + ' · ' + x.status,
            'Priority ' +
              x.priority +
              ' · ' +
              (x.requires === '[]' ? 'No dependencies' : 'Requires ' + x.requires),
          ),
        )
        .join('') || hint('Deadlines apply while queued and waiting for approvals.'),
    ) +
    tile(
      'Decision tools',
      'Compass',
      toolCards(['decide', 'solve', 'forecast']) +
        area('assumptions', 'Assumptions · one per line', d.settings.assumptions.join('\n'), 3) +
        line12(hb('Assume', 'Save assumptions', 'Save')),
      true,
    )
  )
}
function quality12(d) {
  return (
    tile(
      'Evidence coverage',
      'BadgeCheck',
      hint(
        'Claim matching checks wording, numbers and negatives. Review cited lines for meaning. Coverage measures matched claims, not truth.',
      ) +
        (d.accuracy
          .map(
            (r) =>
              `<div class="split"><b>${E(r.model)}</b><span>${Math.round(100 * r.mean)}% · ${r.n} checks</span></div><meter min="0" max="1" value="${r.mean}"></meter>`,
          )
          .join('') || hint('No source checks yet.')) +
        line12(
          hb('Mode', 'Verified answer', 'BookOpen', 'Verified', true),
          hb('Mode', 'Model fusion', 'Layers', 'Fusion'),
        ),
    ) +
    tile(
      'Check history',
      'History',
      d.proofs
        .slice(0, 7)
        .map((r) =>
          row(
            'job',
            r.j,
            'BadgeCheck',
            '#' + r.j + ' · ' + Math.round(100 * r.score) + '% matched',
            r.model + ' · ' + fmt(r.ts),
          ),
        )
        .join('') || hint('Select the Verified mode, attach a source and ask a question.'),
    ) +
    tile(
      'Data tools',
      'Table2',
      toolCards(lookupFeature) + line12(hb('Consistency', 'Check workspace', 'ShieldCheck')),
      true,
    ) +
    tile(
      'Shopping list',
      'Store',
      hint(
        'Compare supplied flat and percentage discounts on a single-currency basket. Prices and coupons come from your list.',
      ) +
        area('cart12', 'Cart and coupon rules', d.cart.items.length ? pack(d.cart) : sampleCommands.cart, 6) +
        line12(hb('Cart', 'Compare and save', 'Calculator', '', true)),
    ) +
    tile(
      'Web research',
      'Globe',
      hint('Use permitted HTTPS sites. Schedule a stock check from its result for ongoing monitoring.') +
        toolCards(['webcompare', 'stock', 'watch', 'research', 'prices']),
    )
  )
}
function code12(d) {
  const files = st.files.filter((f) =>
    f.name.match(/\.(py|js|jsx|ts|tsx|json|html|css|md|sql|txt|go|rs|java|cpp)$/i),
  )
  return (
    tile(
      'Code editor',
      'CodeXml',
      line12(
        `<select id="source12" aria-label="Open source"><option value="">New file</option>${files.map((f) => `<option value="${f.id}">${E(f.name)}</option>`).join('')}</select>`,
        hb('OpenSource', 'Open', 'FolderOpen'),
        hb('Env', 'Environment setup', 'Package'),
      ) +
        txt('path12', 'Filename', 'app.py') +
        area('edit12', 'Source', 'def add(a, b):\n    return a + b\n', 9) +
        `<div id="lint12" class="suggest12" aria-live="polite">Edit to see local feedback and symbol completions.</div>` +
        line12(
          hb('Diff', 'Compare', 'GitCompareArrows'),
          hb('SaveSource', 'Save revision', 'Save', '', true),
          hb('Pair', 'Ask Forge', 'Bot'),
          hb('Refactor', 'Rename symbol', 'Pencil'),
          btn('archive', 'Export project', 'Download'),
        ),
      true,
    ) +
    tile(
      'Local Git repository',
      'GitBranch',
      hint(
        'Checkpoint project source files into a separate Git repository. Restoring a branch adds new workspace revisions.',
      ) +
        txt('branch12', 'Branch or checkpoint name', 'development') +
        txt('author12', 'Commit author', 'Local operator') +
        line12(
          ...['checkpoint', 'branches', 'create', 'restore', 'owners'].map((x) =>
            hb('Git', x[0].toUpperCase() + x.slice(1), '', x),
          ),
        ),
    ) +
    tile(
      'Dependencies and rules',
      'Boxes',
      line12(hb('Deps', 'Dependency status', 'Package'), hb('RunQA', 'Run QA', 'Play')) +
        area('rules12', 'Forbidden dependency rules · src/ui ! backend', d.settings.rules.join('\n'), 3) +
        line12(hb('Rules', 'Save rules', 'Save')),
    ) +
    tile(
      'Table relationships',
      'Database',
      hint('Import CSV or JSON tables. Arrows represent inferred foreign keys such as user_id → users.id.') +
        selectFiles() +
        txt('sql12', 'Optional query', '') +
        line12(hb('SQL', 'Inspect tables', 'Database')),
    ) +
    tile(
      'Mock endpoint',
      'Cable',
      txt('slug12', 'Local route name', 'demo') +
        txt('http12', 'HTTP status', 200, 'number') +
        area('mock12', 'JSON response', '{"ready": true}', 3) +
        line12(hb('Mock', 'Create response', 'Plus'), hb('Unmock', 'Remove', 'Trash2')),
    ) +
    tile('Engineering commands', 'Terminal', toolCards(authorTools), true) +
    tile(
      'Automatic changelog',
      'History',
      d.changes
        .slice(0, 8)
        .map((x) => bullet(x.kind + ' · ' + x.name, 'Revision ' + x.version + ' · ' + fmt(x.ts)))
        .join('') || hint('No new file changes.'),
      true,
    )
  )
}

function knowledge12(d) {
  return (
    tile(
      'Project knowledge',
      'Brain',
      `<p class="summary12">${E(d.summary.text)}</p>` +
        line12(
          btn('memory', 'New note', 'Plus'),
          btn('graph', 'Connections', 'Network'),
          hb('ExportNotes', 'Export JSON', 'Download'),
          hb('ImportNotes', 'Import', 'Upload'),
        ) +
        `<div class="noteList">${st.memories.map((m) => `<div class="note12">${bullet(m.body, m.source + (m.superseded ? ' · superseded by #' + m.superseded : '') + ' · weight ' + m.effective + (m.stale ? ' · due for review' : '') + (m.conflict.length ? ' · conflict with #' + m.conflict.join(', #') : '') + ' · ' + (m.agents.join(', ') || 'All roles'))}${line12(btn('memory', 'Edit #' + m.id, 'Pencil', 'chip', m.id), hb('Revs', 'History', 'History', m.id), m.conflict.length ? hb('Resolve', 'Use this value', 'Check', m.id) : m.superseded ? hb('Reopen', 'Reopen', 'History', m.id) : '')}</div>`).join('')}</div>`,
      true,
    ) +
    tile(
      'Agent studio',
      'Bot',
      hint(
        'Add role preferences keyed by role or by role and mode. Set “Forge / Chat” to override the general Forge style in Chat.',
      ) +
        area('styles12', 'Style preferences JSON', pack(d.settings.styles), 5) +
        line12(
          hb('Styles', 'Save preferences', 'Save'),
          btn('role', 'New agent', 'Plus'),
          hb('Mode', 'Design role', 'Bot', 'Agent designer'),
        ),
    ) +
    tile(
      'Routing',
      'GitBranch',
      hint(
        'When Auto is selected, use measured success rate and latency. Explicit preferences in ROUTES_JSON take priority.',
      ) +
        line12(
          hb(
            'Adaptive',
            d.settings.adaptive ? 'Turn off adaptive routing' : 'Enable adaptive routing',
            'Cpu',
          ),
        ) +
        line12(
          ...Object.keys(st.roles)
            .slice(0, 8)
            .map((n) => btn('useAgent', n, 'Bot', 'chip', n)),
        ),
    ) +
    tile(
      'Agent marketplace',
      'Store',
      hint(
        'Browse starter roles and packages shared in this workspace. Inspect a role before installation. Import and export JSON to exchange roles with other people.',
      ) +
        line12(hb('Publish', 'List a role', 'Plus'), hb('ImportRole', 'Import JSON', 'Upload')) +
        `<div class="tool12">${d.catalog.map((r) => row('hubInspect', r.id, 'Bot', r.name, r.description)).join('')}</div>`,
      true,
    )
  )
}
function devices12(d) {
  const prefs = d.prefs
  return (
    tile(
      'Pair a device',
      'Monitor',
      hint(
        'Use the companion address in the Android app. The dashboard address stays private. Pairing keys appear only once.',
      ) +
        txt('device12', 'Device name', 'Android') +
        txt('ttl12', 'Days until key expires', 7, 'number', 'min="1" max="90"') +
        toggles(
          ['monitor', 'submit', 'notify', 'clipboard', 'scan', 'handOff', 'collaborate', 'control'],
          ['monitor', 'submit', 'notify'],
          'grants',
        ) +
        line12(
          hb('Issue', 'Create key', 'KeyRound', '', true),
          btn('os13Open', 'Pair via QR', 'Smartphone', 'btn', 'devices'),
        ),
    ) +
    tile(
      'Authorized devices',
      'ShieldCheck',
      hint(
        Number(prefs.companion)
          ? 'Companion port ' + prefs.companion
          : 'Companion is off. Set COMPANION_PORT=8791 in .env and restart.',
      ) +
        d.devices
          .map((k) =>
            row(
              'hubRevoke',
              k.id,
              'Trash2',
              k.name + ' · ' + (k.expires * 1000 > Date.now() ? 'Revoke' : 'Expired'),
              JSON.parse(k.scopes).join(', ') + ' · expires ' + fmt(k.expires),
            ),
          )
          .join('') +
        hint('Telegram listener · ' + (prefs.telegram ? 'enabled' : 'disabled')),
    ) +
    tile(
      'Device capabilities',
      'Radar',
      `<div class="checks12">${tags12(Object.entries({ ...d.host, online: navigator.onLine, screen: !!navigator.mediaDevices?.getDisplayMedia, bluetooth: !!navigator.bluetooth }).map(([k, v]) => k + ' · ' + v))}</div>` +
        line12(hb('Bluetooth', 'Connect battery service', 'Radio'), hb('Battery', 'Power status', 'Zap')),
    ) +
    tile(
      'Shared clipboard',
      'Clipboard',
      area('clip12', 'Text · expires after 10 minutes', '', 3) +
        line12(
          hb('CopyAcross', 'Share text', 'Copy'),
          hb('PasteAcross', 'Receive', 'Clipboard'),
          hb('Hand', 'Hand off', 'ArrowRight'),
        ),
    ) +
    tile(
      'Device activity',
      'Bell',
      d.events
        .map((e) =>
          e.kind === 'handoff'
            ? row('prefill', e.body, 'ArrowUpRight', e.body, 'Open draft · ' + e.sender)
            : bullet(e.sender + ' · ' + e.kind, e.body),
        )
        .join('') || hint('Task handoffs and stock alerts will appear here.'),
      true,
    )
  )
}
function workspace12(d) {
  const options = Object.keys(d.templates)
  return (
    tile(
      'Workspaces',
      'FolderKanban',
      hint('Separate profiles for one operator. Use --temporary at launch for a disposable database.') +
        st.projects
          .map((k) => row('switch', k.id, 'Folder', k.name, k.id === p ? 'Open' : 'Switch project'))
          .join('') +
        line12(btn('projects', 'New project', 'Plus'), hb('Pop', 'Detach', 'PanelRight')),
    ) +
    tile(
      'Templates',
      'Layers3',
      txt('proj12', 'New project name', 'Release ' + (st.projects.length + 1)) +
        `<label>Template<select id="type12">${opts(options)}</select></label>` +
        line12(hb('Template', 'Create workspace', 'Plus', '', true)),
    ) +
    tile(
      'Snapshots',
      'History',
      hint(
        'Restore project files, task links, roles, notes and preferences in a new project. Existing work stays untouched.',
      ) +
        txt('snap12', 'Snapshot title', 'Before update') +
        line12(hb('Snapshot', 'Capture', 'Camera')) +
        d.snapshots
          .map((s) => row('hubRestore', s.id, 'History', s.title, 'Restore as new project · ' + fmt(s.ts)))
          .join(''),
    ) +
    tile(
      'Appearance',
      'Palette',
      `<label>Animated wallpaper<select id="wall12">${opts(['Aurora', 'Dusk', 'Ocean', 'None'], d.settings.wallpaper)}</select></label>` +
        line12(
          hb('Wallpaper', 'Apply', 'Check'),
          hb('Wheel', 'Command wheel', 'Command'),
          hb('Terminal', 'Terminal', 'Terminal'),
        ) +
        hint(
          'Press Alt K for the wheel or Alt T for the command palette. Select any item on the right edge to jump to a panel.',
        ),
    ) +
    tile(
      'Personal cloud desktop',
      'Monitor',
      hint(
        'Use the included cloud folder on a host you control. It launches an isolated Linux desktop with container storage and a browser. The host must be running and reachable by SSH.',
      ) + line12(hb('Cloud', 'Show commands', 'Terminal')),
      true,
    )
  )
}
function privacy12(d) {
  const s = d.settings
  return (
    tile(
      'Project permissions',
      'Shield',
      area('denied12', 'Disabled tools or apps, one per line', s.denied.join('\n'), 4) +
        hint(
          'Examples include telegram, github, models, git or app:editor. You can also disable tools globally in .env.',
        ) +
        area('hosts12', 'Permitted hosts, one per line', s.destinations.join('\n'), 4) +
        hint('Empty uses the configured defaults. Web reads also need WEB_HOSTS.') +
        line12(hb('Access', 'Save permissions', 'Check')),
    ) +
    tile(
      'Privacy zones',
      'Lock',
      area('privacy12', 'Mask these phrases in outgoing model text', s.privacy.join('\n'), 4) +
        hint(
          'In VenomDive, freeze the frame and choose Hide area to mask screenshots. Review other images manually. Local records preserve the original text.',
        ) +
        txt(
          'budget12',
          'Estimated daily spend limit · USD, 0 disables',
          s.limits.daily,
          'number',
          'min="0" step=".01"',
        ) +
        txt('idle12', 'Lock after idle minutes · 0 disables', s.limits.idle, 'number', 'min="0" max="1440"') +
        line12(hb('Limit', 'Save limits', 'ShieldCheck'), hb('Lock', 'Lock now', 'Lock')),
    ) +
    tile(
      'Encrypted backup',
      'KeyRound',
      hint(
        'Backs up the complete database, including every project. Store your passphrase separately. Recovery uses restore.py and writes a new file.',
      ) +
        txt('password12', 'Passphrase · 12+ characters', '', 'password', 'autocomplete="new-password"') +
        line12(hb('Encrypt', 'Encrypt and download', 'Download', '', true)),
      true,
    )
  )
}
function canvas12() {
  return tile(
    'Shared project canvas',
    'Network',
    hint(
      'Open the same project in another window or a paired companion. Click to add an annotation. Cursor positions expire after 12 seconds.',
    ) +
      `<div class="room12" tabindex="0" id="room12" aria-label="Collaborative annotation canvas"></div>` +
      line12(hb('Pop', 'Open second view', 'PanelRight')),
    true,
  )
}
function media12() {
  return (
    tile(
      'Creative tools',
      'Clapperboard',
      hint(
        'Select a command to open a draft. Add files in the composer. Storyboard uses the same character design for a given name. Use Media outputs below to reopen results.',
      ) + toolCards(mediaTools),
      true,
    ) +
    tile(
      'Media outputs',
      'Image',
      st.files
        .filter((f) => /\.(png|jpg|jpeg|srt|html)$/i.test(f.name))
        .slice(0, 10)
        .map((f) => row('view', f.id, 'FileText', f.name, size(f.bytes)))
        .join('') || hint('Start with /storyboard or /brand.'),
      true,
    )
  )
}
async function hubPage() {
  const request = ++hubVersion
  clearInterval(roomTimer)
  const d = await work('overview')
  if (page !== 'hub' || request !== hubVersion) return
  data12 = d
  const content = {
    Overview: dashboard12,
    Master: master12,
    Quality: quality12,
    Code: code12,
    Knowledge: knowledge12,
    Devices: devices12,
    Canvas: canvas12,
    Workspace: workspace12,
    Privacy: privacy12,
    Media: media12,
  }[section](d)
  pageHead(
    'Studio',
    'Plan missions, inspect results and manage connected devices.',
    icon('hubPop', 'Detach panel', 'PanelRight') +
      icon('hubRefresh', 'Refresh Studio', 'RefreshCw') +
      hb('Wheel', 'Commands', 'Command'),
    `<div class="hubNav">${Object.entries(modules)
      .map(([s, i]) => btn('hubTab', s, i, 'chip ' + (section === s ? 'on' : ''), s))
      .join(
        '',
      )}</div><div class="hubGrid">${content}</div><nav id="minimap12" aria-label="Page minimap"></nav>`,
  )
  const map = $('#minimap12')
  $$('.hubGrid>article,.hubHero').forEach((el, i) => {
    let b = document.createElement('button')
    b.title = el.querySelector('h3,h2')?.innerText || section
    b.ariaLabel = b.title
    b.onclick = () => el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    map.append(b)
    const observer = new IntersectionObserver(
      (list) => {
        if (!el.isConnected) observer.disconnect()
        else b.className = list[0].isIntersecting ? 'lit' : ''
      },
      { root: main, threshold: 0.25 },
    )
    observer.observe(el)
  })
  if (section === 'Canvas') room12()
  if (section === 'Master') $('#flow12').oninput = () => (flowDraft = val('flow12'))
  if (section === 'Code') {
    window.hubSource = { name: '', text: '', id: 0 }
    $('#edit12').oninput = editLint
  }
}
function room12() {
  const node = $('#room12'),
    sid = crypto.randomUUID().slice(0, 6)
  let cursor = null,
    loading = false,
    selectedProject = p
  const pos = (e) => {
    let box = node.getBoundingClientRect()
    return [(e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height]
  }
  node.onpointermove = (e) => {
    cursor = pos(e)
  }
  node.onclick = async (e) => {
    let [x, y] = pos(e),
      text = prompt('Add a shared annotation')
    if (text && p === selectedProject)
      try {
        await work('share', { data: { op: 'note', x, y, text, session: sid } })
        tick()
      } catch (e) {
        error(e)
      }
  }
  async function tick() {
    if (loading || document.hidden || !node.isConnected || selectedProject !== p) return
    loading = true
    try {
      const r = await work('share', { data: { op: 'room', point: cursor, session: sid } })
      node.replaceChildren()
      function place(x, y, body, kind) {
        const t = document.createElement('span')
        t.className = kind
        t.style.left = Math.min(x * 100, 79) + '%'
        t.style.top = Math.min(y * 100, 88) + '%'
        t.textContent = body
        node.append(t)
      }
      for (const z of r.notes) {
        let b = JSON.parse(z.body)
        place(b.x, b.y, b.text, 'pin12')
      }
      for (const [who, [x, y]] of Object.entries(r.cursors))
        if (!who.endsWith(sid)) place(x, y, '↖ ' + who, 'peer12')
    } catch (e) {
      error(e)
    } finally {
      loading = false
    }
  }
  tick()
  roomTimer = setInterval(tick, 750)
}

async function editLint() {
  clearTimeout(editorTimer)
  const editor = $('#edit12'),
    msg = $('#lint12')
  editorTimer = setTimeout(async () => {
    if (!editor.isConnected) return
    const prefix = editor.value.slice(0, editor.selectionStart).match(/[\w_]+$/)?.[0] || ''
    let r
    try {
      r = await work('lint', { name: val('path12'), source: editor.value })
    } catch (e) {
      return error(e)
    }
    msg.textContent = r.problems[0] || 'No local syntax findings.'
    const words = new Set([
      ...r.symbols,
      ...(editor.value.match(/\b[A-Za-z_]\w{3,}\b/g) || []),
      'return',
      'def',
      'import',
      'function',
      'console',
      'const',
      'class',
      'from',
      'except',
      'while',
      'async',
      'await',
      'print',
      'else',
      'elif',
      'assert',
    ])
    for (const w of Array.from(words)
      .filter((w) => prefix && w.startsWith(prefix) && w !== prefix)
      .slice(0, 5)) {
      const b = document.createElement('button')
      b.textContent = w
      b.className = 'chip'
      b.onclick = () => {
        editor.setRangeText(w, editor.selectionStart - prefix.length, editor.selectionStart, 'end')
        editor.focus()
        editLint()
      }
      msg.append(b)
    }
  }, 260)
}
function wheel12() {
  let commands = [
    ['Master', 'Workflow'],
    ['Code', 'CodeXml'],
    ['Media', 'Palette'],
    ['Devices', 'Monitor'],
    ['Knowledge', 'Brain'],
    ['Workspace', 'Layers'],
    ['Privacy', 'Lock'],
    ['Quality', 'BadgeCheck'],
  ]
  popup(
    'Command wheel',
    `<div class="wheel12">${commands.map(([k, i], n) => `<button data-act="hubTab" data-v="${k}" style="--wheel-x:${50 + 38 * Math.sin((n * Math.PI) / 4)}%;--wheel-y:${50 - 38 * Math.cos((n * Math.PI) / 4)}%">${I(i)}${E(k)}</button>`).join('')}<img src="venom.svg" alt=""></div>`,
  )
}
function terminal12() {
  popup(
    'Local terminal',
    `<section class="glass12">${hint('Run registered Venom commands. Use ↑ for the last command.')}<pre class="code12" id="termOut">/help · List commands</pre><label>Command<input id="term12" autocomplete="off" list="history12" placeholder="/calc 100 - 25"></label><datalist id="history12">${Array.from(
      new Set([...st.jobs.map((x) => x.prompt), ...cfg.tools.map((t) => '/' + t.name)]),
    )
      .filter((v) => v.startsWith('/'))
      .slice(0, 150)
      .map((v) => `<option value="${E(v)}"></option>`)
      .join('')}</datalist></section>` + line12(hb('Shell', 'Execute', 'Play', '', true)),
    true,
  )
  $('#term12').onkeydown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault()
      hubAction('Shell', '').catch(error)
    } else if (e.key === 'ArrowUp')
      e.target.value = st.jobs.find((j) => j.prompt.startsWith('/'))?.prompt || ''
  }
}
function mode12(name, text = '') {
  close()
  selected = []
  parent = 0
  mode = name
  if (name === 'Fusion') {
    if (cfg.models.length < 2) throw Error('Set up two models first.')
    model = 'auto'
  }
  goHome(text)
  if (!['Verified', 'Master'].includes(name) && model === 'local') chooseModel()
}
function fileJSON(fn) {
  let input = document.createElement('input')
  input.type = 'file'
  input.accept = '.json'
  input.onchange = async () => {
    try {
      let file = input.files[0]
      if (file.size > 4000000) throw Error('Use a JSON file below 4 MB.')
      await fn(JSON.parse(await file.text()))
    } catch (e) {
      error(e)
    }
  }
  input.click()
}
function jsonFile(obj, name) {
  download(new Blob([pack(obj)], { type: 'application/json' }), name)
}
function roleReview(r) {
  window.previewRole = r
  popup(
    'Review agent',
    txt('newRole12', 'Role name', r.name) +
      area('newBody12', 'Instructions', r.body, 7) +
      line12(hb('RoleSave', 'Install role', 'Plus', '', true), hb('RoleExport', 'Export JSON', 'Download')),
  )
}
async function hubAction(a, v = '') {
  const id = Number(v)
  const again = async (msg) => {
    close()
    await refresh()
    if (page === 'hub') await hubPage()
    else show(page)
    if (msg) toast(msg)
  }
  const settings = async (value) => {
    await work('prefs', { value })
    await again('Preferences saved')
  }
  if (a === 'Tab') {
    section = v
    close()
    return show('hub')
  }
  if (a === 'Refresh') return again()
  if (a === 'Pop') {
    const url = new URL(location.href)
    url.searchParams.set('studio', section)
    url.searchParams.set('workspace', p)
    url.hash = key
    if (!window.open(url, '_blank', 'popup,width=850,height=840'))
      toast('Allow pop-ups to detach this panel.')
    return
  }
  if (a === 'Command') {
    mode = 'Agent'
    goHome('/' + v + ' ' + (sampleCommands[v] || ''), true)
    return
  }
  if (a === 'Wheel') return wheel12()
  if (a === 'Terminal') return terminal12()
  if (a === 'Shell') {
    const prompt = val('term12').trim(),
      el = $('#termOut')
    if (!prompt.startsWith('/')) throw Error('Enter a slash command.')
    const job = await api('run', { prompt, requestId: crypto.randomUUID() })
    el.textContent = 'Queued mission #' + job
    for (let i = 0; i < 22 && el.isConnected; i++) {
      const r = await api('job', { id: job })
      if (['waiting', 'paused'].includes(r.status)) return openJob(job)
      if (!['queued', 'running'].includes(r.status)) {
        el.textContent = r.answer
        return
      }
      await new Promise((fn) => setTimeout(fn, 380))
    }
    if (el.isConnected) await openJob(job)
    return
  }
  if (a === 'Widgets') return settings({ widgets: checked('widgets') })
  if (a === 'Wallpaper') return settings({ wallpaper: val('wall12') })
  if (a === 'Assume') return settings({ assumptions: parseList('assumptions') })
  if (a === 'Load') {
    flowDraft = pack(initialPlan)
    $('#flow12').value = flowDraft
    return
  }
  if (a === 'Dry' || a === 'Execute') {
    const prompt = val('flow12'),
      r = await work('plan', { flow: prompt })
    if (a === 'Dry')
      return popup(
        'Dry run',
        line12(
          tags12([r.seconds + ' s estimate', r.calls + ' model calls max', r.writes + ' planned writes']),
        ) +
          r.steps
            .map((x) =>
              bullet(
                x.id + ' → ' + x.agent + ' · /' + x.tool,
                'Priority ' +
                  x.priority +
                  ' · impact ' +
                  x.risk +
                  '/100 · ' +
                  x.repeat +
                  ' iteration(s) · ' +
                  (x.after.length ? 'after ' + x.after.join(', ') : 'ready') +
                  (x.checkpoint ? ' · review required' : ''),
              ),
            )
            .join('') +
          hint(
            'No commands were executed. Estimates use earlier mission durations or a default for new work.',
          ),
      )
    return start({
      mode: 'Master',
      prompt,
      model: val('route12'),
      timeout: val('seconds12'),
      deadline: val('due12') ? new Date(val('due12')).getTime() / 1000 : 0,
      requires: parseList('needs12').map(Number),
    })
  }
  if (a === 'Resume') {
    await work('recover', { id })
    return openJob(id)
  }
  if (a === 'Mode') return mode12(v)
  if (a === 'Consistency') return report12('Consistency check', await work('consistency'))
  if (a === 'Cart') {
    const x = await work('cart', { value: JSON.parse(val('cart12')) })
    return popup(
      'Coupon comparison',
      bullet('Subtotal', String(x.total)) +
        x.offers
          .map((o, i) =>
            bullet((i === 0 ? 'Best · ' : '') + o.code, 'Save ' + o.discount + ' · Pay ' + o.net),
          )
          .join('') +
        hint('One offer at a time. Final terms are set by the store.'),
    )
  }
  if (a === 'OpenSource') {
    const id = Number(val('source12'))
    if (!id) {
      window.hubSource = { name: '', text: '', id: 0 }
      $('#path12').value = 'new.py'
      $('#edit12').value = ''
      return
    }
    const r = await api('file', { id })
    const text = await dataBlob(r.b64).text()
    if (text.length > 160000) throw Error('Choose a source under 160,000 characters.')
    window.hubSource = { id, name: r.name, text }
    $('#path12').value = r.name
    $('#edit12').value = text
    editLint()
    return
  }
  if (a === 'SaveSource' || a === 'Pair') {
    const name = val('path12'),
      text = val('edit12')
    if (name !== hubSource.name && st.files.some((x) => x.name === name))
      throw Error('Open the latest file first to edit it.')
    const id = await api('save', { name, text, id: hubSource.name === name ? hubSource.id : 0 })
    window.hubSource = { id, name, text }
    await refresh()
    if (a === 'Pair') {
      agent = 'Forge'
      parent = 0
      mode = 'Chat'
      selected = [{ id, name }]
      goHome('Review this code, propose a minimal improvement and suggest a test.')
      if (model === 'local') chooseModel()
      return
    }
    if (!$('#source12 option[value="' + id + '"]')) $('#source12').append(new Option(name, String(id)))
    $('#source12').value = id
    toast('Revision saved.')
    return
  }
  if (a === 'Diff') {
    const prev = hubSource.text.split('\n'),
      next = val('edit12').split('\n')
    const lines = Array.from({ length: Math.max(prev.length, next.length) }, (_, i) =>
      prev[i] === next[i]
        ? ''
        : `<div><small>${i + 1}</small><del>${E(prev[i])}</del><ins>${E(next[i])}</ins></div>`,
    ).join('')
    popup('Uncommitted differences', '<div class="diff12">' + (lines || 'No changes.') + '</div>', true)
    return
  }
  if (a === 'Refactor')
    return popup(
      'Rename across project',
      hint(
        'Python identifiers are tokenized. Other supported source files use word matching. Check strings, comments and name collisions in the preview.',
      ) +
        txt('old12', 'Existing name') +
        txt('new12', 'Replacement') +
        hb('Preview', 'Preview changes', 'Eye'),
    )
  if (a === 'Preview') {
    const params = { old: val('old12'), new: val('new12') },
      diff = await work('rename', params)
    window.renameDraft = { ...params, confirm: diff.digest }
    return report12(
      'Review ' + diff.count + ' files',
      diff.preview,
      hb('Apply', 'Apply as revisions', 'Check', '', true),
    )
  }
  if (a === 'Apply') {
    await work('rename', window.renameDraft)
    return again('Revisions saved.')
  }
  if (a === 'Git') {
    if (v === 'restore' && !confirm('Restore the selected branch as new project file revisions?')) return
    const out = await work('git', { action: v, name: val('branch12'), author: val('author12') })
    await refresh()
    return report12('Git · ' + v, out)
  }
  if (a === 'Rules') return settings({ rules: parseList('rules12') })
  if (a === 'Env')
    return report12(
      'Set up a local environment',
      'In the extracted application directory, run\n\npython setup_local.py\n\nUse --extras to install optional packages into .venv. The launchers will use that environment.',
    )
  if (a === 'Deps')
    return popup(
      'Dependency health',
      (await work('deps'))
        .map((x) => bullet(x.requirement, x.status + ' ' + x.version + ' · ' + x.file))
        .join(''),
    )
  if (a === 'RunQA') return start({ prompt: '/qa', model: 'local' })
  if (a === 'SQL') {
    const r = await work('schema', { files: chooseIds(), query: val('sql12') })
    return popup(
      'Table relationships',
      `<div class="tool12">${Object.entries(r.fields)
        .map(([k, cols]) => bullet(k + ' · ' + r.rows[k] + ' rows', cols.join('  ·  ')))
        .join('')}</div>` +
        r.edges
          .map(
            (e) =>
              `<div class="dbLink">${E(e[0] + '.' + e[1])} ${I('ArrowRight')} ${E(e[2] + '.' + e[3])}</div>`,
          )
          .join('') +
        (r.sql ? `<pre class="code12">${E(r.sql + '\n' + pack(r.results))}</pre>` : ''),
      true,
    )
  }
  if (a === 'Mock')
    return report12(
      'Local JSON mock',
      location.origin +
        (await work('mock', {
          slug: val('slug12'),
          code: val('http12'),
          response: JSON.parse(val('mock12')),
        })),
    )
  if (a === 'Unmock') {
    await work('unmock', { slug: val('slug12') })
    return toast('Endpoint removed.')
  }

  if (a === 'Styles') return settings({ styles: JSON.parse(val('styles12')) })
  if (a === 'Adaptive') return settings({ adaptive: !data12.settings.adaptive })
  if (a === 'ExportNotes') return jsonFile(st.memories, 'venom-notes.json')
  if (a === 'ImportNotes')
    return fileJSON(async (notes) => {
      await work('import', { notes })
      await again('Imported new notes.')
    })
  if (a === 'Resolve') {
    const note = st.memories.find((r) => r.id === id)
    if (!note?.conflict.length) throw Error('Reload the notes and try again.')
    if (
      !confirm('Use this value for future context? Other versions stay available for review.\n\n' + note.body)
    )
      return
    await work('resolve', { id, ids: note.conflict })
    return again('Conflict resolved.')
  }
  if (a === 'Reopen') {
    await work('reopen', { id })
    return again('Note reopened.')
  }
  if (a === 'Revs') {
    const rows = await work('revisions', { id })
    return popup(
      'Note revisions',
      rows
        .map((r) =>
          row('hubRestoreNote', r.id, 'History', r.body, 'Restore · ' + r.source + ' · ' + fmt(r.ts)),
        )
        .join('') || hint('No saved revisions for this note.'),
    )
  }
  if (a === 'RestoreNote') {
    await work('noteRestore', { id })
    return again('Note restored.')
  }
  if (a === 'Publish')
    return popup(
      'List a local role',
      `<label>Custom agent<select id="publishRole12">${opts(Object.keys(st.roles).filter((k) => !cfg.base.includes(k)))}</select></label>` +
        txt('desc12', 'Description') +
        hb('AddRole', 'List in this workspace', 'Store'),
    )
  if (a === 'AddRole') {
    await work('publish', { name: val('publishRole12'), description: val('desc12') })
    return again('Role listed.')
  }
  if (a === 'Inspect') return roleReview(data12.catalog.find((x) => x.id === id))
  if (a === 'ImportRole') return fileJSON(roleReview)
  if (a === 'RoleSave' || a === 'RoleExport') {
    const role = { name: val('newRole12'), body: val('newBody12') }
    if (a === 'RoleExport') return jsonFile(role, 'venom-role.json')
    await work('install', { role })
    return again('Role installed.')
  }
  if (a === 'Issue') {
    const token = await work('pair', { name: val('device12'), days: val('ttl12'), scopes: checked('grants') })
    await again()
    return popup(
      'Device key',
      hint('Copy this private key into the companion app. Revoke the device if the key is lost.') +
        area('secret12', 'Shown once', token, 2) +
        hb('CopyKey', 'Copy', 'Copy'),
    )
  }
  if (a === 'CopyKey') {
    await navigator.clipboard.writeText(val('secret12'))
    toast('Copied.')
    return
  }
  if (a === 'Revoke') {
    if (confirm('Revoke this device key?')) {
      await work('revoke', { id })
      return again('Key revoked.')
    }
    return
  }
  if (a === 'Bluetooth') {
    if (!navigator.bluetooth) throw Error('This browser does not support Web Bluetooth.')
    const d = await navigator.bluetooth.requestDevice({ filters: [{ services: ['battery_service'] }] })
    const gatt = await d.gatt.connect()
    try {
      const service = await gatt.getPrimaryService('battery_service'),
        ch = await service.getCharacteristic('battery_level')
      return report12(d.name || 'Bluetooth device', (await ch.readValue()).getUint8(0) + '% battery')
    } finally {
      gatt.disconnect()
    }
  }
  if (a === 'Battery') {
    if (!navigator.getBattery)
      throw Error('Battery reporting unavailable. The Android companion checks battery level natively.')
    let b = await navigator.getBattery()
    return report12(
      'Power status',
      Math.round(b.level * 100) +
        '% · ' +
        (b.charging ? 'Charging' : 'On battery') +
        '\nUpdates slow down below 20% on battery.',
    )
  }
  if (['CopyAcross', 'PasteAcross', 'Hand'].includes(a)) {
    const op = { CopyAcross: 'clip', PasteAcross: 'paste', Hand: 'handoff' }[a]
    const r = await work('share', { data: { op, text: val('clip12') } })
    if (op === 'paste') {
      $('#clip12').value = r.text
      await navigator.clipboard.writeText(r.text)
    }
    return toast(op === 'paste' ? 'Received shared text.' : 'Shared with paired devices.')
  }
  if (a === 'Template' || a === 'Restore') {
    let dest
    if (a === 'Restore') {
      const name = prompt('Name for the restored project', 'Restored ' + id)
      if (!name) return
      dest = await work('branch', { id, name })
    } else dest = await work('template', { name: val('proj12'), template: val('type12') })
    return action('switch', String(dest))
  }
  if (a === 'Snapshot') {
    await work('snapshot', { title: val('snap12') })
    return again('Snapshot captured.')
  }
  if (a === 'Access') return settings({ denied: parseList('denied12'), destinations: parseList('hosts12') })
  if (a === 'Limit')
    return settings({
      privacy: val('privacy12').split('\n').filter(Boolean),
      limits: { idle: +val('idle12'), daily: +val('budget12') },
    })
  if (a === 'Lock') return lock12()
  if (a === 'Encrypt') {
    const passphrase = val('password12')
    $('#password12').value = ''
    download(dataBlob(await work('encrypt', { passphrase })), 'venom-backup.v12')
    return
  }
  if (a === 'Cloud')
    return report12(
      'On your private Linux host',
      'From the cloud folder on your host\n\nbash start.sh\n\nFrom your computer\n\nssh -N -L 6080:127.0.0.1:6080 your-account@your-host\n\nOpen http://127.0.0.1:6080/vnc.html and connect.\nSee cloud/README.md for storage and shutdown.',
    )
  if (a === 'RetryQueue') return flush12()
}
function lock12() {
  if (!key) return
  sessionStorage.removeItem('venom')
  key = ''
  OS13.leave()
  VenomDive.close()
  releaseDive()
  release()
  close()
  main.replaceChildren()
  location.reload()
}
let savePower = false,
  pendingFlush = false
navigator
  .getBattery?.()
  .then((b) => {
    const check = () => {
      savePower = !b.charging && b.level < 0.2
      document.body.classList.toggle('economy', savePower)
    }
    b.onlevelchange = b.onchargingchange = check
    check()
  })
  .catch(() => {})
const pendingKey = () => 'va.offline.' + st.workspaceId + '.' + p
async function queue12(job) {
  if (!st?.workspaceId || st.temporary) throw Error('The temporary session is offline. Reconnect and retry.')
  const current = JSON.parse(localStorage.getItem(pendingKey()) || '[]')
  if (current.length >= 20) throw Error('Offline queue full.')
  if (
    !confirm('The local worker is unavailable. Save this mission in this browser and resend when connected?')
  )
    return
  current.push({ ...job, requestId: job.requestId || crypto.randomUUID() })
  localStorage.setItem(pendingKey(), JSON.stringify(current))
  toast('Mission queued on this device.')
}
async function flush12() {
  if (pendingFlush || !st?.workspaceId || !key || st.temporary || st.p !== p) return
  const which = pendingKey(),
    project = p,
    rows = JSON.parse(localStorage.getItem(which) || '[]')
  if (!rows.length) return
  pendingFlush = true
  try {
    while (rows.length && project === p) {
      await api('run', rows[0])
      const snapshot = JSON.parse(localStorage.getItem(which) || '[]').filter(
        (j) => j.requestId !== rows[0].requestId,
      )
      localStorage.setItem(which, JSON.stringify(snapshot))
      rows.shift()
    }
    toast('Offline missions submitted.')
  } catch (e) {
    if (!(e instanceof TypeError)) toast(e.message)
  } finally {
    pendingFlush = false
  }
}
function localTick12() {
  if (!st || !key) return
  const idle = Number(st.limits?.idle || 0)
  if (idle && Date.now() - lastActivity > idle * 60000) return lock12()
  document.body.dataset.wall = st.wallpaper || 'Aurora'
  window.venomLive = st.jobs.filter((j) => ['running', 'queued'].includes(j.status)).length
  OS13.tick()
  let first = st.alerts?.[0]
  if (first && lastNotify && first.id > lastNotify) {
    toast(first.sender + ' · ' + first.body.slice(0, 130))
    if (get('notifications') === 'yes') notice(first.sender + ' · ' + first.body.slice(0, 130))
  }
  lastNotify = first?.id || -1
  if (page === 'hub' && section === 'Overview' && $('#hLive') && !VenomDive.active()) {
    let js = st.jobs.slice(0, 35)
    $('#hLive').innerHTML =
      missionStrip(js) +
      line12(
        tags12([
          js.length + ' recent',
          js.filter((j) => j.status === 'done').length + ' done',
          window.venomLive + ' active',
        ]),
      )
  }
  flush12()
}
for (const evt of ['pointerdown', 'keydown', 'wheel', 'touchstart'])
  document.addEventListener(
    evt,
    () => {
      lastActivity = Date.now()
    },
    { passive: true },
  )
document.addEventListener('keydown', (e) => {
  if (!st || modal.open || !e.altKey || e.repeat) return
  if (e.code === 'KeyK' || e.code === 'KeyT') {
    e.preventDefault()
    e.code === 'KeyK' ? wheel12() : terminal12()
  }
})
window.addEventListener('online', () => flush12())
setInterval(() => {
  if (st && st.limits?.idle && Date.now() - lastActivity > st.limits.idle * 60000) lock12()
}, 1000)
