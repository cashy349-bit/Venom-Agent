'use strict'
const OS13 = (() => {
  const apps = {
    mind: ['Intelligence', 'Brain'],
    build: ['Release', 'Boxes'],
    preview: ['Preview', 'Smartphone'],
    monitor: ['Mini browser', 'Monitor'],
    devices: ['Devices', 'Radio'],
    fleet: ['Agents', 'Bot'],
    movie: ['Replay', 'Play'],
    style: ['Themes', 'Palette'],
  }
  const ask = (op, x = {}) => api('workspace13', { op, ...x })
  const b = (a, label, i = '', v = '', c = 'btn') => btn('os13' + a, label, i, c, v)
  const pick = (opts, sel = '') =>
    opts
      .map((v) => `<option ${v === sel ? 'selected' : ''} value="${E(v)}">${E(v || 'Default')}</option>`)
      .join('')
  const field = (text, body) => `<label class="field13"><small>${E(text)}</small>${body}</label>`
  const group = (t, s) => `<section class="box13"><h3>${E(t)}</h3>${s}</section>`
  const quiet = matchMedia('(prefers-reduced-motion: reduce)')
  let last = {},
    z = 20,
    stream,
    sequence = 0,
    loading = false,
    score = 0,
    prefs = {},
    brand
  const presets = [
    ['Emerald', '#71f4c1', '#090c0f', '#101418'],
    ['Ultraviolet', '#c4adff', '#0d0a19', '#18152c'],
    ['Glacier', '#8ae5ff', '#061118', '#0e202f'],
    ['Ember', '#ffb37a', '#150e0b', '#231a17'],
  ]
  function mood() {
    if (window.audioLevel > 0.01) return 'listening'
    if (st?.jobs.some((j) => j.status === 'waiting')) return 'review'
    if (window.venomLive) return 'working'
    return { failed: 'concerned', done: 'happy' }[st?.jobs[0]?.status] || 'ready'
  }
  function orb(el, tint, force = false) {
    if (!force && get('particle13') === 'yes') return animateCore(el, tint)
    const ctx = el.getContext('2d')
    el.width = el.height = 640
    let lastTime = -Infinity
    function paint(now) {
      if (!el.isConnected) return
      requestAnimationFrame(paint)
      if (document.hidden || now - lastTime < (quiet.matches || savePower ? 350 : 33)) return
      lastTime = now
      const t = quiet.matches ? 0 : now / 1150,
        face = mood(),
        pulse = quiet.matches ? 0 : Math.max(window.audioLevel || 0, window.venomLive ? 0.35 : 0),
        rad = 197 + 7 * Math.sin(t) + pulse * 34
      ctx.setTransform(1, 0, 0, 1, 320, 320)
      ctx.clearRect(-320, -320, 640, 640)
      const gl = ctx.createRadialGradient(0, 0, 65, 0, 0, 309)
      gl.addColorStop(0, tint + '72')
      gl.addColorStop(1, tint + '00')
      ctx.fillStyle = gl
      ctx.fillRect(-320, -320, 640, 640)
      const wave = (r, shift) => {
        ctx.beginPath()
        for (let j = 0; j <= 160; j++) {
          const a = (Math.PI * j) / 80
          const v =
            r *
            (1 +
              0.049 * Math.sin(3 * a + 1.3 * t + shift) +
              0.037 * Math.sin(5 * a - 1.1 * t + shift * 0.8) +
              (0.017 + pulse * 0.04) * Math.cos(8 * a + t * 2 - shift))
          ctx.lineTo(v * Math.cos(a), v * Math.sin(a))
        }
        ctx.closePath()
      }
      const glass = ctx.createRadialGradient(-50, -72, 12, 0, 0, rad * 1.06)
      for (const [k, c] of [
        [0, '#163335'],
        [0.55, '#071818'],
        [0.76, '#0e2b30'],
        [0.94, tint + 'ab'],
        [1, tint],
      ])
        glass.addColorStop(k, c)
      wave(rad, 0)
      ctx.fillStyle = glass
      ctx.fill()
      ctx.globalCompositeOperation = 'screen'
      for (let n = 0; n < 32; n++) {
        wave(rad + 25 - n * 2.9, n * 0.135)
        ctx.lineWidth = n === 10 ? 3.6 : 1.5
        ctx.strokeStyle =
          n === 10 ? '#eeffff' : tint + ['23', '3a', '65', 'a1', '47', '34', '17', '10'][Math.floor(n / 4)]
        ctx.stroke()
      }
      for (let n = 0; n < 76; n++) {
        const a = n * 2.4 + t * ((n % 3) + 1) * 0.06,
          r = rad + 42 + 29 * Math.sin(12 * n + t)
        ctx.fillStyle = tint + (n % 3 ? '67' : 'ed')
        ctx.beginPath()
        ctx.arc(r * Math.cos(a), r * Math.sin(a), 1 + (n % 3), 0, 7)
        ctx.fill()
      }
      ctx.globalCompositeOperation = 'source-over'
      if (get('face13') !== 'off') {
        const blink = t % 5 > 4.88 && t > 1
        ctx.lineWidth = 11
        ctx.lineCap = 'round'
        ctx.shadowColor = tint
        ctx.shadowBlur = 21
        ctx.strokeStyle = tint
        for (const s of [-1, 1]) {
          const x = s * 47 + (face === 'working' ? Math.sin(t * 3) * 8 : 0),
            y = face === 'review' && s === 1 ? -16 : 0
          ctx.beginPath()
          if (face === 'happy' || blink) {
            ctx.moveTo(x - 13, y - 8)
            ctx.quadraticCurveTo(x, y - (blink ? 8 : 34), x + 13, y - 8)
          } else {
            ctx.moveTo(x + (face === 'concerned' ? -s * 8 : 0), y - 23)
            ctx.lineTo(x, y - 4)
          }
          ctx.stroke()
        }
        ctx.beginPath()
        ctx.lineWidth = 7
        if (face === 'listening') ctx.ellipse(0, 35, 16, 5 + 16 * pulse, 0, 0, 7)
        else {
          ctx.moveTo(-19, 34)
          ctx.quadraticCurveTo(0, face === 'concerned' ? 14 : face === 'happy' ? 65 : 42, 19, 34)
        }
        ctx.stroke()
        ctx.shadowBlur = 0
      }
    }
    requestAnimationFrame(paint)
  }
  function paintTheme(arr) {
    if (
      !Array.isArray(arr) ||
      arr.length !== 4 ||
      arr.slice(1).some((x) => typeof x !== 'string' || !/^#[0-9a-f]{6}$/i.test(x))
    )
      throw Error('A theme needs three six-digit hex colors.')
    const bright = (c) =>
      [0.2126, 0.7152, 0.0722].reduce((s, k, i) => s + k * parseInt(c.slice(i * 2 + 1, i * 2 + 3), 16), 0)
    if (bright(arr[2]) > 91 || bright(arr[3]) > 104 || bright(arr[1]) - bright(arr[3]) < 65)
      throw Error('Choose a brighter accent or darker surfaces for legibility.')
    brand = [String(arr[0] || 'Personal').slice(0, 42), ...arr.slice(1)]
    accent = brand[1]
    for (const [i, k] of ['--mint', '--bg', '--panel'].entries())
      document.documentElement.style.setProperty(k, brand[i + 1])
    set('accent', accent)
    set('theme13', JSON.stringify(brand))
    if ($('#liquid13')) {
      let old = $('#liquid13')
      let fresh = old.cloneNode()
      old.replaceWith(fresh)
      orb(fresh, accent, true)
    }
  }
  function intro(cfg) {
    $('#intro13')?.remove()
    let panel = document.createElement('button')
    panel.id = 'intro13'
    panel.className = cfg.effect === 'rise' ? 'rise13' : 'zoom13'
    panel.style.setProperty('--delay', Math.max(1, Math.min(6, Number(cfg.seconds) || 2)) + 's')
    panel.innerHTML = `<b>${E(String(cfg.name || 'Venom Agent').slice(0, 44))}</b><small>Tap to skip</small>`
    panel.onclick = () => panel.remove()
    document.body.append(panel)
    setTimeout(
      () => panel.remove(),
      quiet.matches ? 550 : parseFloat(panel.style.getPropertyValue('--delay')) * 1000,
    )
  }
  function boot() {
    try {
      if (get('theme13'))
        paintTheme([JSON.parse(get('theme13'))[0], accent, ...JSON.parse(get('theme13')).slice(2)])
      prefs = JSON.parse(get('boot13') || '{}')
      if (prefs.enabled && !launchOptions.size) intro(prefs)
    } catch {
      prefs = {}
    }
  }
  function stop() {
    if (stream) stream.getTracks().forEach((t) => t.stop())
    stream = null
    if ($('#watch13')) $('#watch13').srcObject = null
  }
  function leave() {
    for (const k of Object.keys(apps)) destroy(k)
    stop()
    sequence++
    loading = false
    last = {}
    score = 0
    document.body.classList.remove('desktop13')
  }
  function mount() {
    document.body.classList.add('desktop13')
    main.innerHTML = `<div class="os13" id="os13"><div class="wall13"></div>
  <section class="floor13"><div class="top13"><div><span class="stamp13">VENOM &nbsp; / &nbsp; OS 1.3</span><h1 id="greet13">Workspace</h1></div>${b('New', 'New mission', 'Plus', '', 'primary')}</div>
  <div class="cols13"><section class="hero13"><span class="stamp13">Agent core</span><canvas id="liquid13" aria-hidden="true"></canvas><div id="pulse13"></div></section>
  <div class="right13"><section class="card13"><div class="split"><h3>Resources</h3><small id="now13"></small></div><div id="rings13"></div><small id="use13">Sampling host…</small></section>
  <section class="card13"><div class="split"><h3>Mission feed</h3>${b('Island', 'Expand', 'ArrowUpRight', '', 'chip')}</div><div id="feed13"></div></section></div></div>
  <div class="line">${b('Open', '3D agent view', 'Bot', 'fleet', 'chip')}${b('Open', 'Pair a device', 'Smartphone', 'devices', 'chip')}${b('Open', 'Customize desktop', 'Palette', 'style', 'chip')}</div></section>
  <div id="windows13"></div><nav class="dock13" aria-label="Desktop apps">${Object.entries(apps)
    .map(
      ([k, [title, ic]]) =>
        `<button data-act="os13Open" data-v="${k}" id="dock-${k}" title="${title}">${I(ic)}<span>${title}</span></button>`,
    )
    .join('')}</nav></div>`
    $('#os13').onpointermove = (e) => {
      if (quiet.matches) return
      let r = e.currentTarget.getBoundingClientRect()
      e.currentTarget.style.setProperty('--x13', ((e.clientX - r.left) / r.width) * 100 + '%')
      e.currentTarget.style.setProperty('--y13', ((e.clientY - r.top) / r.height) * 100 + '%')
    }
    orb($('#liquid13'), accent, true)
    updateFeed(st.jobs)
    tick()
  }
  function recent(jobs, n = 6) {
    if (!jobs.length) return '<p>Start a mission to populate this feed.</p>'
    return jobs
      .slice(0, n)
      .map((j) =>
        row(
          'job',
          j.id,
          'Terminal',
          '#' + j.id + ' · ' + (j.title || j.prompt),
          j.agent + ' · ' + j.mode,
          tag(j.status),
        ),
      )
      .join('')
  }
  function updateFeed(jobs) {
    const active = jobs.filter((j) => ['waiting', 'running', 'queued', 'paused'].includes(j.status))
    score = jobs.length ? jobs.filter((j) => j.status === 'done').length / jobs.length : 0
    $('#os13').style.setProperty('--score13', score)
    $('#os13').dataset.mood = mood()
    $('#greet13').textContent = active.length
      ? active.length + ' active mission' + (active.length === 1 ? '' : 's')
      : 'Your workspace'
    $('#pulse13').innerHTML =
      `<span class="dot"></span> ${E(mood())} · ${jobs.filter((j) => j.status === 'done').length}/${jobs.length} complete`
    $('#now13').textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    $('#feed13').innerHTML = recent([...active, ...jobs.filter((j) => !active.includes(j))], 3)
  }
  function rings(m) {
    let box = $('#rings13')
    if (!box) return
    const nums = [
      ['CPU', m.cpu],
      ['RAM', m.ram],
      ['GPU', m.gpu],
      ['Tokens', (m.tokens / Math.max(1, m.goal)) * 100],
    ]
    if (!box.childNodes.length)
      box.innerHTML = nums
        .map(
          ([name]) =>
            `<div><svg viewBox="0 0 90 90" aria-hidden="true"><circle cx="45" cy="45" r="38"/><circle pathLength="100" cx="45" cy="45" r="38"/></svg><b></b><small>${name}</small></div>`,
        )
        .join('')
    nums.forEach(([name, v], i) => {
      const child = box.children[i]
      child.querySelector('circle:last-child').style.strokeDashoffset =
        100 - Math.max(0, Math.min(100, v || 0))
      child.querySelector('b').textContent = v == null ? '—' : Math.round(v) + '%'
      child.title =
        v == null
          ? 'No supported sensor'
          : name === 'Tokens'
            ? '24-hour usage relative to your display target'
            : name + ' use on host'
    })
    $('#use13').textContent =
      `${m.tokens.toLocaleString()} / ${m.goal.toLocaleString()} tokens · 24 h · — unavailable`
  }
  async function tick() {
    if (modal.open && $('#island13')) {
      const active = st.jobs.filter((j) => ['waiting', 'queued', 'running', 'paused'].includes(j.status))
      $('#island13').innerHTML = recent(active.length ? active : st.jobs)
    }
    if (!$('#os13') || loading || !key) return
    const s = sequence
    loading = true
    try {
      const f = await ask('fleet')
      if (s !== sequence || !$('#os13')) return
      last = f
      updateFeed(f.jobs)
      rings(f.metrics)
      if ($('#near13')) devices(f.devices)
      if ($('#space13')) plot()
      if ($('#src13')?.value && $('#track13')?.checked) {
        const opt = $('#src13').selectedOptions[0],
          updated = st.files.find((v) => v.name === opt.textContent)
        if (updated && String(updated.id) !== opt.value) {
          opt.value = String(updated.id)
          await loadPreview()
        }
      }
    } catch (e) {
      if (s === sequence) error(e)
    } finally {
      if (s === sequence) loading = false
    }
  }
  function raise(w) {
    w.style.zIndex = ++z
  }
  function windowFor(k) {
    let node = $('#win13-' + k)
    if (node) {
      node.hidden = false
      raise(node)
      return null
    }
    const [label, ic] = apps[k],
      dock = $('#dock-' + k)
    node = document.createElement('section')
    node.id = 'win13-' + k
    node.className = 'win13'
    node.setAttribute('aria-label', label)
    node.innerHTML = `<header>${I(ic)}<b class="fill">${label}</b>${icon('os13Min', 'Minimize', 'Minus', k)}${icon('os13Max', 'Maximize', 'Maximize', k)}${icon('os13Close', 'Close window', 'X', k)}</header><div class="content13">Opening…</div>`
    const parent = $('#windows13')
    parent.append(node)
    dock.classList.add('running13')
    const n = parent.childElementCount % 5
    node.style.left = Math.max(0, (parent.clientWidth - node.offsetWidth) / 2 + (n - 2) * 19) + 'px'
    node.style.top = 10 + 10 * n + 'px'
    const handle = node.firstElementChild
    node.onpointerdown = () => raise(node)
    handle.onpointerdown = (e) => {
      if (e.target.closest('button') || node.classList.contains('big13') || innerWidth < 721) return
      handle.setPointerCapture(e.pointerId)
      let l = node.offsetLeft - e.clientX,
        t = node.offsetTop - e.clientY
      handle.onpointermove = (f) => {
        node.style.left = Math.max(0, Math.min(parent.clientWidth - node.offsetWidth, f.clientX + l)) + 'px'
        node.style.top = Math.max(0, Math.min(parent.clientHeight - node.offsetHeight, f.clientY + t)) + 'px'
      }
      handle.onlostpointercapture = () => (handle.onpointermove = null)
    }
    const reflow = new ResizeObserver(() => {
      if (node.hidden || !node.isConnected || node.classList.contains('big13')) return
      node.style.left = Math.max(0, Math.min(parent.clientWidth - node.offsetWidth, node.offsetLeft)) + 'px'
      node.style.top = Math.max(0, Math.min(parent.clientHeight - node.offsetHeight, node.offsetTop)) + 'px'
    })
    reflow.observe(parent)
    reflow.observe(node)
    node.detach = () => reflow.disconnect()
    raise(node)
    return node.lastElementChild
  }

  function assessment(r) {
    return (
      group(
        'Task assessment',
        `<div class="line">${tag(r.difficulty)}${tag(r.length + ' reply')}</div><p>${E(r.signals.join(' · '))}</p><small>Estimates from wording, attached files and mode</small>`,
      ) +
      group('Missing information', E(r.missing.join(' ') || 'No obvious gaps detected.')) +
      group(
        'Freshness',
        E(r.freshness.join(' ') || 'No time-sensitive wording detected. Verify important facts separately.'),
      ) +
      (r.notes
        ? group(
            'Selected context',
            `<p>Matched terms · ${E(r.terms.join(', ') || 'None')}</p><small>These snippets were included in the model input. Scores measure retrieval relevance.</small>${r.notes.map((m) => `<p>#${m.id} · ${E(m.source)} · relevance ${E(m.relevance)} · weight ${E(m.weight)}<br>${E(m.excerpt)}</p>`).join('')}`,
          )
        : '')
    )
  }
  async function intelligence(el) {
    const d = await ask('intelligence'),
      q = d.prefs
    const sel = (id, list, v) => `<select id="${id}">${pick(list, v)}</select>`
    el.innerHTML =
      group(
        'Response preferences',
        field(
          'Answer length',
          sel('length13', ['adaptive', 'brief', 'normal', 'detailed', 'off'], q.length),
        ) +
          '<small>Auto routing by difficulty. Configured agent routes take priority.</small><div class="grid13">' +
          ['quick', 'standard', 'complex']
            .map((k) => field(k, sel(k + '13', ['', ...cfg.models], q.routes[k])))
            .join('') +
          '</div>' +
          field(
            'Project vocabulary · one term = definition per line',
            `<textarea id="terms13" rows="4" placeholder="VA = Venom Agent">${E(
              Object.entries(q.terms)
                .map(([k, v]) => k + ' = ' + v)
                .join('\n'),
            )}</textarea>`,
          ) +
          (d.candidates.length
            ? 'Repeated terms · tap to define<div class="line">' +
              d.candidates.map((x) => b('Term', x, 'Plus', x, 'chip')).join('') +
              '</div>'
            : '') +
          b('Prefs', 'Save preferences', 'Check', '', 'primary'),
      ) +
      group(
        'Model compatibility',
        Object.entries(d.caps)
          .map(
            ([name, r]) =>
              `<div class="split"><strong>${E(name)}</strong>${b('Discover', 'Read catalog', 'RefreshCw', name, 'chip')}</div><small>${E(r.source)} · ${['vision', 'audio', 'tools'].map((k) => k + ' ' + (r[k] === true ? 'yes' : r[k] === false ? 'no' : '?')).join(' · ')} · context ${E(r.context || '?')}</small>`,
          )
          .join('') || 'No model configured. Set provider details on the host.',
      ) +
      group(
        'Knowledge review',
        d.updates.map((m) => `<p>${E(m.reason)} · #${m.id}<br>${E(m.body)}</p>`).join('') +
          (!d.updates.length ? '<p>No conflicting or aging notes found.</p>' : '') +
          btn('go', 'Open memory', 'Brain', 'chip', 'memory'),
      ) +
      group(
        'Prompt testing',
        'Draft a model comparison using required and excluded phrases. One call per variant.' +
          b(
            'Draft',
            'Prepare a test',
            'Pencil',
            '/prompttest ' +
              JSON.stringify({
                variants: ['Explain TCP in one sentence', 'In one line, define TCP and reliability'],
                include: ['reliable'],
                exclude: [],
              }),
          ),
      ) +
      group(
        'Merge conversations',
        'Select 2–6 completed missions. Both originals are retained.' +
          `<div class="options13">${
            st.jobs
              .filter((j) => j.status === 'done')
              .map(
                (j) =>
                  `<label><input type="checkbox" value="${j.id}" name="join13"> #${j.id} · ${E(j.prompt.slice(0, 65))}</label>`,
              )
              .join('') || 'Complete a mission first.'
          }</div>` +
          b('Join', 'Draft merge', 'GitBranch'),
      )
  }
  async function releasePanel(el) {
    const d = await ask('release')
    const line = (label, stat, txt = '') =>
      `<div><div class="split"><b>${E(label)}</b>${tag(stat)}</div><small>${E(txt)}</small></div>`
    el.innerHTML =
      group(
        'Release readiness',
        d.checks.map((x) => line(x.name, x.result, x.detail)).join('') +
          b('Reload', 'Refresh checks', 'RefreshCw', 'build'),
      ) +
      group(
        'Build commands',
        'Open a draft, attach files as needed and review before running.' +
          `<div class="line">${['/figma', '/apidocs', "/sqlplan SELECT * FROM products WHERE name = 'Venom'", '/designkit', '/release', '/unused', '/sizes', '/compat'].map((t) => b('Draft', t.split(' ')[0], 'Terminal', t, 'chip')).join('')}</div>`,
      ) +
      group(
        'Complexity heatmap',
        `<small>Estimated paths by Python function or JavaScript / TypeScript file. More branches appear warmer.</small><div class="heat13">${d.heat.map((h) => `<div style="--heat:${Math.max(5, 157 - h.score * 11)}"><b>${h.score} · ${E(h.symbol)}</b><small>${E(h.name)} L${h.line}</small></div>`).join('') || 'Add source files to the project.'}</div>`,
      ) +
      group(
        'Unused candidates',
        d.unused.map((v) => `<small>${E(v)}</small>`).join('') || 'No candidates detected.',
      ) +
      group(
        'Python compatibility',
        d.matrix
          .map((x) =>
            line(
              x.name,
              x.status,
              Object.entries(x.targets)
                .map(([v, s]) => v + ' ' + s)
                .join(' · '),
            ),
          )
          .join(''),
      ) +
      group(
        'Project size · ' + size(d.total),
        d.sizes
          .map(
            (t) =>
              `<div><div class="split"><span>${E(t.name)}</span><b>${size(t.bytes)}</b></div><meter min="0" max="${d.total || 1}" value="${t.bytes}"></meter></div>`,
          )
          .join('') || 'No project files.',
      )
  }
  function preview(el) {
    el.innerHTML =
      field(
        'Project HTML',
        `<select id="src13"><option value="">Scratch preview</option>${st.files
          .filter((t) => /\.html?$/i.test(t.name))
          .map((t) => `<option value="${t.id}">${E(t.name)}</option>`)
          .join('')}</select>`,
      ) +
      `<div class="line"><label><input id="track13" type="checkbox" checked> Follow saved revisions</label>${b('Load', 'Reload file', 'RefreshCw', '', 'chip')}</div>` +
      field(
        'Viewport',
        `<select id="device13">${pick(['360 × 800 · Android', '390 × 844 · Phone', '412 × 915 · Android', '768 × 1024 · Tablet', '1024 × 768 · Landscape'])}</select>`,
      ) +
      `<div class="device13"><iframe id="frame13" title="Isolated HTML preview" sandbox="" referrerpolicy="no-referrer"></iframe></div>
  <small>HTML and inline CSS only. Edits stay in this preview. Scripts, links, external requests and forms are disabled.</small>` +
      field('Live source', '<textarea id="markup13" rows="5" spellcheck="false"></textarea>')
    const input = $('#markup13'),
      box = el.querySelector('.device13'),
      frame = $('#frame13')
    const sizeFrame = () => {
      const [w, h] = $('#device13').value.match(/\d+/g).map(Number),
        scale = Math.min(1, (box.clientWidth - 6) / w, 540 / h)
      frame.width = w
      frame.height = h
      frame.style.transform = 'scale(' + scale + ')'
      box.style.height = Math.max(0, h * scale + 4) + 'px'
    }
    const o = new ResizeObserver(() => {
      if (el.isConnected) sizeFrame()
    })
    o.observe(el)
    el.cleanup = () => o.disconnect()
    $('#src13').onchange = () => loadPreview().catch(error)
    $('#device13').onchange = sizeFrame
    input.oninput = () => {
      $('#track13').checked = false
      renderFrame()
    }
    input.value =
      '<style>body{background:#081116;color:#e9ffff;padding:10vw;font:18px system-ui}b{color:#71f4c1}h1{font-size:12vw;line-height:1.06}</style><b>VENOM / STUDIO</b><h1>Live mobile preview</h1>Edit the source or choose an HTML file.'
    if ($('#src13').options.length > 1) {
      $('#src13').selectedIndex = 1
      loadPreview().catch(error)
    } else renderFrame()
  }
  async function loadPreview() {
    const field = $('#src13'),
      id = Number(field.value)
    if (!id) return
    const r = await api('file', { id })
    const text = await dataBlob(r.b64).text()
    if (!field.isConnected || Number(field.value) !== id) return
    if (text.length > 500000) throw Error('Choose an HTML file under 500,000 characters.')
    $('#markup13').value = text
    renderFrame()
  }
  function renderFrame() {
    const frame = $('#frame13')
    const t = document.createElement('template')
    t.innerHTML = $('#markup13').value
    t.content
      .querySelectorAll('meta,script,base,object,embed,link,iframe,frame,template,portal,noscript,svg,math')
      .forEach((n) => n.remove())
    for (const n of t.content.querySelectorAll('*')) {
      for (const a of [...n.attributes]) {
        if (
          ![
            'style',
            'class',
            'id',
            'role',
            'disabled',
            'checked',
            'selected',
            'placeholder',
            'value',
            'type',
            'alt',
            'width',
            'height',
            'dir',
            'lang',
            'title',
            'colspan',
            'rowspan',
          ].includes(a.name) &&
          !(
            n.tagName === 'IMG' &&
            a.name === 'src' &&
            /^data:image\/(png|jpeg|gif|webp);base64,/i.test(a.value)
          )
        )
          n.removeAttribute(a.name)
      }
    }
    frame.srcdoc = `<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';img-src data:;base-uri 'none';form-action 'none'"><style>html{background:white}</style>${t.innerHTML}`
  }
  function devices(list) {
    $('#near13').innerHTML =
      list
        .map(
          (d) =>
            `<div class="split"><b>${E(d.name)}</b>${tag(d.state)}</div><small>${d.seen ? 'Last seen ' + E(fmt(d.seen)) : 'Awaiting first sync'} · ${E(JSON.parse(d.scopes).join(', '))}</small>`,
        )
        .join('') || '<p>No clients have paired yet.</p>'
  }
  async function pair(el) {
    el.innerHTML =
      group(
        'Paired devices',
        '<div id="near13" class="stack"></div><small>Online indicates a sync within 85 seconds. Manage permissions in Studio.</small>',
      ) +
      group(
        'Pair by QR',
        field(
          'Companion origin · private HTTPS or same-device loopback',
          '<input id="origin13" value="http://127.0.0.1:8791">',
        ) +
          field('Device name', '<input id="phone13" maxlength="60" value="My Android">') +
          field('Session length in days', '<input type="number" id="days13" min="1" max="90" value="7">') +
          `<div class="options13">${['monitor', 'notify', 'submit', 'control', 'handOff', 'scan', 'clipboard', 'collaborate'].map((t) => `<label><input type="checkbox" name="scope13" ${t === 'monitor' ? 'checked' : ''} value="${t}"> ${t === 'control' ? 'Pause and resume' : t}</label>`).join('')}</div>
  <small>Enable the companion listener on your host first. The invitation works once within two minutes.</small>${b('QR', 'Generate QR', 'Smartphone', '', 'primary')}<div id="code13"></div>`,
      )
    const data = await ask('presence')
    if (el.isConnected) devices(data)
  }
  async function qr() {
    const box = $('#code13')
    box.replaceChildren()
    const response = await ask('qr', {
      name: $('#phone13').value,
      days: Number($('#days13').value),
      origin: $('#origin13').value,
      scopes: $$('[name=scope13]:checked').map((x) => x.value),
    })
    if (!box.isConnected) return
    const m = response.matrix,
      c = document.createElement('canvas')
    c.width = c.height = m.length * 8
    const g = c.getContext('2d')
    g.fillStyle = 'white'
    g.fillRect(0, 0, c.width, c.height)
    g.fillStyle = 'black'
    m.forEach((row, y) =>
      row.forEach((on, x) => {
        if (on) g.fillRect(x * 8, y * 8, 8, 8)
      }),
    )
    const label = document.createElement('p')
    label.textContent = 'Scan in Venom Companion · expires ' + clock(response.expires)
    box.replaceChildren(c, label)
    box.scrollIntoView({ block: 'nearest' })
    setTimeout(() => {
      if (c.isConnected) box.textContent = 'Invitation expired or used.'
    }, 120000)
  }
  function monitor(el) {
    el.innerHTML = `<div class="line">${b('Watch', 'Choose tab', 'Monitor', '', 'primary')}${b('Stop', 'Stop viewing', 'X')}</div><video id="watch13" autoplay muted playsinline></video><small id="watchNote13">Choose a browser tab in your browser’s sharing dialog. This view stays local with no recording or audio. Closing this window or leaving the desktop stops sharing.</small>`
  }
  function replay(el, id) {
    const choices = st.jobs
      .map(
        (j) =>
          `<option value="${j.id}" ${Number(id) === j.id ? 'selected' : ''}>#${j.id} · ${E(j.prompt.slice(0, 62))}</option>`,
      )
      .join('')
    if (!choices) {
      el.textContent = 'Start a mission first.'
      return
    }
    el.innerHTML =
      field('Mission', `<select id="film13">${choices}</select>`) + '<div id="movie13" class="stack"></div>'
    const change = () => playfilm(el, Number($('#film13').value)).catch(error)
    $('#film13').onchange = change
    change()
  }
  async function playfilm(el, id) {
    el.cleanup?.()
    const scene = $('#movie13'),
      m = await ask('timeline', { id })
    if (!scene.isConnected || Number($('#film13').value) !== id) return
    const steps = [
      { stage: 'Mission #' + id, detail: m.prompt },
      ...m.steps,
      { stage: m.status, detail: 'End of recorded events' },
    ]
    let pos = 0,
      playing = !quiet.matches,
      interval
    scene.innerHTML = `<div id="screen13"></div><input id="seek13" aria-label="Replay position" type="range" min="0" max="${steps.length - 1}" value="0"><div class="line"><button class="btn" id="play13">Play</button><select id="speed13" aria-label="Playback speed">${pick(['0.5×', '1×', '2×', '4×'], '1×')}</select>${btn('job', 'Open mission', 'ArrowUpRight', 'chip', id)}</div><small>Plays recorded events only. No actions are repeated.</small>`
    const draw = () => {
      clearTimeout(interval)
      const x = steps[pos]
      $('#screen13').innerHTML =
        `<article><div class="stamp13">${pos + 1} / ${steps.length} &nbsp; ${x.ts ? E(clock(x.ts)) : ''}</div><h2>${E(x.stage)}</h2><p>${E(x.detail)}</p></article>`
      $('#seek13').value = pos
      if (pos >= steps.length - 1) playing = false
      $('#play13').textContent = playing ? 'Pause' : 'Play'
      if (playing)
        interval = setTimeout(
          () => {
            if (el.isConnected) {
              pos++
              draw()
            }
          },
          2200 / parseFloat($('#speed13').value),
        )
    }
    el.cleanup = () => clearTimeout(interval)
    $('#seek13').oninput = (e) => {
      pos = Number(e.target.value)
      playing = false
      draw()
    }
    $('#play13').onclick = () => {
      if (pos === steps.length - 1) pos = 0
      playing = !playing
      draw()
    }
    $('#speed13').onchange = draw
    draw()
  }

  let yaw = 0,
    pitch = 0.14,
    chosen = ''
  function plot() {
    const box = $('#space13')
    if (!box) return
    const all = last.jobs || st.jobs
    const names = [...new Set([...all.map((x) => x.agent), ...(last.roles || [])])]
    if (!names.includes(chosen)) chosen = names[0]
    const track = box.querySelector('div')
    const list = names.slice(0, 24)
    if (chosen && !list.includes(chosen)) list.push(chosen)
    const count = list.length
    track.innerHTML = list
      .map((name, i) => {
        const y0 = 1 - (2 * (i + 0.5)) / count,
          a = i * 2.39996 + yaw,
          r = Math.sqrt(1 - y0 * y0),
          x = r * Math.cos(a),
          z0 = r * Math.sin(a)
        const y = y0 * Math.cos(pitch) - z0 * Math.sin(pitch),
          z1 = y0 * Math.sin(pitch) + z0 * Math.cos(pitch)
        const factor = 1 / (1 - z1 * 0.27)
        const working = all.some(
          (j) => j.agent === name && ['running', 'waiting', 'queued'].includes(j.status),
        )
        return `<button data-act="os13Select" data-v="${E(name)}" class="node13 ${working ? 'active13' : ''} ${name === chosen ? 'selected13' : ''}" style="left:${50 + x * 34 * factor}%;top:${50 + y * 38 * factor}%;z-index:${Math.round((z1 + 1) * 100)};transform:translate(-50%,-50%) scale(${factor});opacity:${0.78 + z1 * 0.2}">${E(name)}</button>`
      })
      .join('')
    const select = $('#role13')
    if (select.options.length !== names.length || !names.every((v, i) => select.options[i].value === v))
      select.innerHTML = pick(names, chosen)
    select.value = chosen || ''
    const jobs = all.filter((v) => v.agent === chosen)
    $('#roles13').innerHTML = jobs.length ? recent(jobs, 10) : '<p>No recent missions for this agent.</p>'
  }
  function graph(el) {
    el.innerHTML = `<small>Drag the sphere or use the arrow keys to rotate. Select an agent to see its missions.</small><div id="space13" tabindex="0" aria-label="3D agent view"><div></div></div>
  <div class="line"><select id="role13" aria-label="Selected agent"></select>${b('Assign', 'New mission', 'Plus', '', 'chip')}</div><div id="roles13"></div>`
    const box = $('#space13')
    box.onpointerdown = (e) => {
      if (e.target.closest('button')) return
      box.setPointerCapture(e.pointerId)
      let x = e.clientX,
        y = e.clientY,
        a = yaw,
        r = pitch
      box.onpointermove = (f) => {
        yaw = a + (f.clientX - x) * 0.012
        pitch = r - (f.clientY - y) * 0.012
        plot()
      }
      box.onlostpointercapture = () => (box.onpointermove = null)
    }
    box.onkeydown = (e) => {
      if (!e.key.startsWith('Arrow')) return
      e.preventDefault()
      yaw += e.key === 'ArrowLeft' ? -0.2 : e.key === 'ArrowRight' ? 0.2 : 0
      pitch += e.key === 'ArrowUp' ? 0.2 : e.key === 'ArrowDown' ? -0.2 : 0
      plot()
    }
    $('#role13').onchange = (e) => {
      chosen = e.target.value
      plot()
    }
    plot()
  }
  function themes(el) {
    let theme = brand || ['Personal', accent, '#090c0f', '#101418']
    const toggle = (id, text, on) =>
      `<label><input type="checkbox" id="${id}" ${on ? 'checked' : ''}> ${text}</label>`
    el.innerHTML =
      group(
        'Theme marketplace',
        '<small>Browse local palettes or exchange theme files. Themes contain colors and a title only.</small><div class="pal13">' +
          presets
            .map(
              ([name, c, d, e], i) =>
                `<button style="color:${c};background:linear-gradient(125deg,${e},${d})" data-act="os13Preset" data-v="${i}">${I('Zap')}${E(name)}</button>`,
            )
            .join('') +
          '</div>' +
          field('Theme title', `<input id="themeTitle13" maxlength="42" value="${E(theme[0])}">`) +
          `<div class="grid13">${['Accent', 'Background', 'Panel'].map((v, i) => field(v, `<input type="color" id="color13-${i}" value="${E(theme[i + 1])}">`)).join('')}</div>` +
          `<div class="line">${b('Apply', 'Apply colors', 'Check', '', 'primary')}${b('Export', 'Export JSON', 'Download')}</div>` +
          field('Import theme file', '<input type="file" id="import13" accept=".json">'),
      ) +
      group(
        'Launch animation',
        field(
          'Startup title',
          `<input maxlength="44" id="launchName13" value="${E(prefs.name || 'Venom Agent')}">`,
        ) +
          field('Movement', `<select id="effect13">${pick(['rise', 'zoom'], prefs.effect)}</select>`) +
          field(
            'Duration in seconds',
            `<input type="number" min="1" max="6" value="${E(prefs.seconds || 2)}" id="seconds13">`,
          ) +
          toggle('introOn13', 'Play on startup', prefs.enabled) +
          toggle('osOn13', 'Open Venom OS on startup', get('launchOS') === 'yes') +
          toggle('faceOn13', 'Show expressive face', get('face13') !== 'off') +
          toggle('particleOn13', 'Use particles on the mission screen', get('particle13') === 'yes') +
          '<div class="line">' +
          b('Intro', 'Preview', 'Play') +
          b('Boot', 'Save startup', 'Check', '', 'primary') +
          '</div>',
      )
    $('#import13').onchange = async (e) => {
      try {
        const file = e.target.files[0]
        if (!file || file.size > 8192) throw Error('Choose a theme under 8 KB.')
        const data = JSON.parse(await file.text())
        if (data.format !== 'venom-theme-1') throw Error('Unrecognized theme.')
        paintTheme(data.palette)
        themes(el)
        toast('Theme applied')
      } catch (e) {
        error(e)
      }
    }
  }
  async function open(k, id) {
    if (page !== 'os') show('os')
    if (k === 'movie' && id && $('#win13-movie')) destroy('movie')
    const el = windowFor(k)
    if (!el) return
    try {
      await {
        mind: intelligence,
        build: releasePanel,
        preview,
        monitor,
        devices: pair,
        fleet: graph,
        movie: replay,
        style: themes,
      }[k](el, id)
    } catch (e) {
      el.textContent = e.message
      error(e)
    }
  }
  function destroy(k) {
    const node = $('#win13-' + k)
    if (!node) return
    if (k === 'monitor') stop()
    node.lastElementChild.cleanup?.()
    node.detach()
    node.remove()
    $('#dock-' + k)?.classList.remove('running13')
  }
  async function action(a, v) {
    if (a === 'Open') return open(v)
    if (a === 'Close') return destroy(v)
    if (a === 'Min') {
      $('#win13-' + v).hidden = true
      return
    }
    if (a === 'Max') {
      $('#win13-' + v).classList.toggle('big13')
      return
    }
    if (a === 'Island') {
      const jobs = st.jobs.filter((j) => ['waiting', 'queued', 'running', 'paused'].includes(j.status))
      return popup(
        'Live activity',
        `<div id="island13">${recent(jobs.length ? jobs : st.jobs)}</div><div class="line">${btn('go', 'All missions', 'Activity', 'btn', 'runs')}${btn('go', 'Venom OS', 'Monitor', 'btn', 'os')}</div>`,
      )
    }
    if (a === 'Inspect' || a === 'Review') {
      const r = await (a === 'Inspect'
        ? ask('inspect', { id: Number(v) })
        : ask('assess', { prompt: $('#prompt')?.value || draft, files: selected.map((f) => f.id), mode }))
      return popup(a === 'Inspect' ? 'Context · #' + v : 'Review draft', assessment(r))
    }
    if (a === 'Replay') return open('movie', v)
    if (a === 'Reload') {
      destroy(v)
      return open(v)
    }
    if (a === 'Draft') return goHome(v, true)
    if (a === 'New') return goHome('', true)
    if (a === 'Assign') {
      if (chosen) agent = chosen
      return goHome('', true)
    }
    if (a === 'Select') {
      chosen = v
      return plot()
    }
    if (a === 'QR') return qr()
    if (a === 'Load') return loadPreview()
    if (a === 'Watch') {
      const screen = $('#watch13')
      if (!navigator.mediaDevices?.getDisplayMedia) throw Error('Tab sharing is unavailable in this browser.')
      stop()
      const selected = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false })
      if (!screen.isConnected || stream) {
        selected.getTracks().forEach((t) => t.stop())
        return
      }
      stream = selected
      screen.srcObject = stream
      stream.getVideoTracks()[0].onended = () => {
        if (stream === selected) stop()
      }
      try {
        await screen.play()
      } catch (e) {
        if (stream !== selected || !screen.isConnected) return
        stop()
        throw e
      }
    }
    if (a === 'Stop') return stop()
    if (a === 'Discover') {
      const el = $('#win13-mind .content13')
      await ask('catalog', { alias: v })
      if (el.isConnected) {
        await intelligence(el)
        toast('Catalog checked')
      }
      return
    }
    if (a === 'Term') {
      const text = $('#terms13')
      text.value += (text.value ? '\n' : '') + v + ' = '
      text.focus()
      return
    }
    if (a === 'Prefs') {
      const terms = Object.fromEntries(
        $('#terms13')
          .value.split('\n')
          .filter((v) => v.trim())
          .map((line) => {
            const i = line.indexOf('=')
            if (i < 1 || !line.slice(i + 1).trim()) throw Error('Use one term = definition per line.')
            return [line.slice(0, i).trim(), line.slice(i + 1).trim()]
          }),
      )
      await ask('preferences', {
        prefs: {
          terms,
          length: $('#length13').value,
          routes: Object.fromEntries(
            ['quick', 'standard', 'complex'].map((k) => [k, $('#' + k + '13').value]),
          ),
        },
      })
      return toast('Preferences saved for this project')
    }
    if (a === 'Join') {
      const ids = $$('[name=join13]:checked').map((n) => n.value)
      if (ids.length < 2 || ids.length > 6) throw Error('Select 2–6 missions.')
      return goHome('/merge ' + ids.join(' '), true)
    }
    if (a === 'Preset') {
      paintTheme(presets[Number(v)])
      return themes($('#win13-style .content13'))
    }
    if (a === 'Apply' || a === 'Export') {
      paintTheme([$('#themeTitle13').value, ...[0, 1, 2].map((i) => $('#color13-' + i).value)])
      if (a === 'Export') {
        const link = document.createElement('a')
        link.download = 'venom-theme.json'
        link.href = URL.createObjectURL(
          new Blob([JSON.stringify({ format: 'venom-theme-1', palette: brand }, null, 2)], {
            type: 'application/json',
          }),
        )
        link.click()
        setTimeout(() => URL.revokeObjectURL(link.href), 1000)
      }
      return toast('Theme applied')
    }
    if (a === 'Intro' || a === 'Boot') {
      const data = {
        enabled: $('#introOn13').checked,
        effect: $('#effect13').value,
        name: $('#launchName13').value,
        seconds: Math.min(6, Math.max(1, Number($('#seconds13').value) || 2)),
      }
      if (a === 'Intro') return intro(data)
      prefs = data
      set('boot13', JSON.stringify(data))
      set('launchOS', $('#osOn13').checked ? 'yes' : 'no')
      set('face13', $('#faceOn13').checked ? 'on' : 'off')
      set('particle13', $('#particleOn13').checked ? 'yes' : 'no')
      return toast('Startup preferences saved on this browser')
    }
  }
  return { boot, mount, leave, orb, tick, action }
})()
