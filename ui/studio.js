'use strict'
let diveStream = null,
  diveShot = null,
  diveMarks = [],
  diveMaskStart = null,
  diveShareId = 0,
  diveGuideId = 0,
  diveJob = null
const diveNotes = new Map()
const diveExamples = ['Show Title', 'Type Launch plan into Title', 'Click Save note', 'Run /brief']
function diveArt() {
  let waves = '',
    stars = ''
  for (let i = 0; i < 43; i++) {
    const r = i / 42,
      dy = i * 3.1
    waves += `<path d="M -20 ${222 - dy * 0.3} C 140 ${276 - dy * 1.38}, 219 ${-70 + dy * 2}, 378 ${119 + dy * 0.42} S 534 ${210 - dy}, 645 ${23 + dy * 0.28}" fill="none" stroke="url(#diveColor)" stroke-opacity="${0.17 + 0.44 * (1 - r)}" stroke-width=".85"/>`
  }
  for (let i = 0; i < 94; i++) {
    stars += `<circle cx="${(i * 57.83) % 605}" cy="${12 + Math.sin(i * 2.25) ** 2 * 215}" r="${0.6 + (i % 5 === 0 ? 0.8 : 0)}" fill="#acffe8" opacity="${0.09 + (i % 6) * 0.066}"/>`
  }
  return `<svg class="diveArt" aria-hidden="true" viewBox="0 0 610 260" fill="none">
 <defs>
 <linearGradient id="diveColor"><stop stop-color="#6cffbe" stop-opacity="0"/><stop offset=".4" stop-color="#6affa9"/><stop offset=".7" stop-color="#35d0e7"/><stop offset="1" stop-color="#8685ff"/></linearGradient>
 <linearGradient id="diveCursor" x1=".22" y1=".08" x2=".64" y2="1"><stop stop-color="#f2fffc"/><stop offset=".51" stop-color="#65ffc6"/><stop offset="1" stop-color="#2596bf"/></linearGradient>
 <radialGradient id="diveHalo"><stop stop-color="#43f4c5" stop-opacity=".37"/><stop offset="1" stop-color="#4eaabd" stop-opacity="0"/></radialGradient></defs>
 ${stars}${waves}
 <g transform="translate(395 128)"><circle r="134" fill="url(#diveHalo)"/>
 <g stroke="#adfff2" stroke-width=".74"><circle r="97" opacity=".34" stroke-dasharray="2 7"/><circle r="82" opacity=".28"/><circle r="67" opacity=".4"/><circle r="58" opacity=".69" fill="#0b242b" fill-opacity=".86"/></g>
 <g class="diveSpin"><circle r="82" stroke="#a9ffdc" stroke-linecap="round" stroke-width="2.5" stroke-dasharray="35 159 10 311"/><circle r="4" cx="0" cy="-82" fill="#9afadc"/><circle r="3" cx="-67" cy="0" fill="#e7fffc"/></g>
 <g transform="rotate(-14)"><path d="M-21-29Q-22-35-17-32L28 5Q33 9 27 10L8 12L-4 32Q-6 35-8 30Z" fill="url(#diveCursor)" stroke="#d6fff9" stroke-width="1.5" stroke-linejoin="round"/><path d="M-20-30 8 12-6 32Z" fill="#008974" opacity=".42"/></g></g></svg>`
}
function diveStudio() {
  const note = diveNotes.get(p) || { title: '', text: 'Review the app on mobile and desktop.' }
  main.innerHTML = `<section class="page divePage">
 <div class="diveBanner">${diveArt()}<div class="diveIntro">
 <div class="diveEyebrow">${I('Crosshair')} Tab control</div>
 <h1>Venom<span>Dive</span></h1><p>Speak or type a command. Preview each click and text edit before it happens.</p>
 <div class="line">${btn('diveToggle', VenomDive.active() ? 'Stop controller' : 'Open controller', 'MousePointer2', 'primary')}<kbd>Alt V</kbd></div></div></div>
 <div class="diveGrid"><div class="tile stack">
 <div class="split"><h2>Try a command</h2>${I('Command')}</div>
 <p>Pick an example to load it into the controller. Press Enter to try it.</p>
 <div class="diveList">${diveExamples.map((s, i) => `<button data-act="diveSample" data-v="${i}">${I(['Focus', 'Keyboard', 'MousePointer2', 'Terminal'][i])}<span>${s}</span>${I('ArrowUpRight')}</button>`).join('')}</div></div>
 <div class="tile stack diveNote"><div class="split"><h2>Practice note</h2>${I('NotebookPen')}</div>
 <label>Title<input id="diveTitle" aria-label="Title" maxlength="88" placeholder="Your note title" value="${E(note.title)}"></label>
 <label>Note<textarea id="diveText" aria-label="Note" rows="3" maxlength="15000">${E(note.text)}</textarea></label>
 <div class="line">${btn('diveSave', 'Save note', 'Save')}<small id="diveSaved" role="status">Saves to Files</small></div></div></div>
 <div class="tile diveCapture">
 <div class="split"><div class="stack"><h3>${I('Monitor')} Screen preview</h3><p>Share one surface, freeze a frame and mark it. Only saved frames go into Files.</p></div><div class="actions">${btn('diveShare', 'Share screen', 'ScreenShare') + btn('diveImport', 'Open image', 'Image')}</div></div>
 <input id="diveInput" type="file" hidden accept="image/jpeg,image/png,image/webp">
 <div id="diveReview" hidden>
 <p id="diveHint" role="status"></p><video id="diveVideo" muted autoplay playsinline hidden></video><canvas id="diveCanvas" hidden aria-label="Select a position to place a numbered marker"></canvas>
 <div class="line" id="diveMediaActions"></div></div></div>
 <div class="tile diveExtras"><div class="stack"><h3>${I('Sparkles')} Model guidance</h3>
 <p>Ask where to find a control. Review the labels before sharing them with your selected model. The answer only highlights a match.</p>
 <div class="line">${btn('model', 'Choose model', 'Cpu')}<small id="diveModel"></small></div></div>
 <div class="stack"><h3>${I('Globe')} Use another tab</h3><p>Load <strong>VenomDive-Extension</strong> as an unpacked extension in a Chromium browser. Use its toolbar button or <kbd>Alt Shift V</kbd> on an ordinary page.</p><small>The extension works independently of your workspace.</small></div></div>
 <div class="diveHint">${I('Info')}<span>Drag the controller by its header. Esc clears a pending step. Press Esc twice to close. Voice features depend on your browser.</span></div>
 </section>`
  $('#diveTitle').oninput = $('#diveText').oninput = () => {
    diveNotes.set(p, { title: $('#diveTitle').value, text: $('#diveText').value })
    $('#diveSaved').textContent = 'Unsaved changes'
  }
  $('#diveInput').onchange = (e) => {
    const file = e.target.files[0]
    if (file) openDiveImage(file).catch(error)
    e.target.value = ''
  }
  updateDiveModel()
}
function updateDiveModel() {
  if ($('#diveModel'))
    $('#diveModel').textContent =
      model === 'local' ? 'Local commands only' : model === 'auto' ? 'Auto routing' : model
}
function updateDiveToggle() {
  const button = $('.diveIntro [data-act="diveToggle"]')
  if (button)
    button.outerHTML = btn(
      'diveToggle',
      VenomDive.active() ? 'Stop controller' : 'Open controller',
      'MousePointer2',
      'primary',
    )
}
function cancelGuide() {
  diveGuideId++
  if (diveJob && p === diveJob.project) api('control', { id: diveJob.id, cmd: 'cancel' }).catch(() => {})
  diveJob = null
}
async function matchControl(question, labels, chosen) {
  if (!cfg.models.length || chosen === 'local')
    throw Error('Select a language model in VenomDive to request guidance.')
  const t = ++diveGuideId,
    project = p
  const prompt = JSON.stringify({ goal: question, controls: labels.map((label, i) => [i + 1, label]) })
  const id = await api('run', { mode: 'Guide', prompt, model: chosen })
  if (t !== diveGuideId || p !== project) {
    if (p === project) api('control', { id, cmd: 'cancel' }).catch(() => {})
    return -1
  }
  diveJob = { id, project }
  const start = performance.now()
  try {
    while (t === diveGuideId && p === project) {
      const job = await api('job', { id })
      if (job.status === 'done') return /^\d{1,2}$/.test(job.answer.trim()) ? Number(job.answer) - 1 : -1
      if (!['queued', 'running'].includes(job.status)) throw Error(job.answer || 'Guidance interrupted.')
      if (performance.now() - start > 105000) {
        await api('control', { id, cmd: 'cancel' })
        throw Error('Guidance timed out.')
      }
      await new Promise((done) => setTimeout(done, 430))
    }
  } finally {
    if (diveJob?.id === id) diveJob = null
  }
  return -1
}
function toggleDive() {
  if (!VenomDive.active()) mic?.stop()
  VenomDive.toggle({
    run: async (command) => {
      const id = await api('run', { prompt: command, mode: 'Agent', model, agent })
      await refresh()
      await openJob(id)
    },
    guide: matchControl,
    model: () => model,
    scroller: () => main,
    lang: () => get('lang'),
    cancel: cancelGuide,
    stop: () => {
      releaseDive()
      updateDiveToggle()
      if (st) shell()
    },
  })
  updateDiveToggle()
}
function releaseDive() {
  diveMaskStart = null
  diveShareId++
  const s = diveStream
  diveStream = null
  if (s) s.getTracks().forEach((track) => track.stop())
  diveMarks = []
  diveShot = null
  const video = $('#diveVideo')
  if (video) {
    video.srcObject = null
    video.hidden = true
    const c = $('#diveCanvas')
    c.width = c.height = 1
    c.hidden = true
    $('#diveReview').hidden = true
    $('#diveMediaActions').replaceChildren()
  }
}
async function shareDive() {
  if (!navigator.mediaDevices?.getDisplayMedia)
    throw Error('Screen sharing is unavailable in this browser. Use Open image to mark a screenshot.')
  releaseDive()
  const t = diveShareId
  const s = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false })
  if (t !== diveShareId || page !== 'dive') {
    s.getTracks().forEach((x) => x.stop())
    return
  }
  diveStream = s
  const video = $('#diveVideo')
  s.getVideoTracks()[0].onended = () => {
    if (s === diveStream) releaseDive()
  }
  video.srcObject = s
  video.hidden = false
  $('#diveReview').hidden = false
  $('#diveHint').textContent = 'Live preview on this device. Freezing one frame ends screen sharing.'
  $('#diveMediaActions').innerHTML =
    btn('diveFreeze', 'Freeze frame', 'Camera', 'primary') + btn('diveDiscard', 'Stop sharing', 'Square')
  try {
    await video.play()
  } catch (e) {
    if (s === diveStream) {
      releaseDive()
      throw e
    }
  }
}
async function openDiveImage(file) {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 8388608)
    throw Error('Choose a PNG, JPEG or WebP image up to 8 MiB.')
  releaseDive()
  const t = diveShareId
  const img = await createImageBitmap(file)
  try {
    if (t === diveShareId && page === 'dive') freezeDive(img, img.width, img.height)
  } finally {
    img.close()
  }
}
function freezeDive(source, w, h) {
  if (!(w > 0 && h > 0)) throw Error('Wait until the preview is ready.')
  const shot = document.createElement('canvas')
  const scale = Math.min(1, 1920 / Math.max(w, h))
  shot.width = Math.max(1, Math.round(w * scale))
  shot.height = Math.max(1, Math.round(h * scale))
  const ctx = shot.getContext('2d')
  ctx.fillStyle = '#101418'
  ctx.fillRect(0, 0, shot.width, shot.height)
  ctx.drawImage(source, 0, 0, shot.width, shot.height)
  releaseDive()
  diveShot = shot
  const c = $('#diveCanvas')
  c.width = shot.width
  c.height = shot.height
  c.hidden = false
  c.onclick = (e) => {
    const b = c.getBoundingClientRect()
    const pt = [((e.clientX - b.x) * c.width) / b.width, ((e.clientY - b.y) * c.height) / b.height]
    if (diveMaskStart) {
      if (!diveMaskStart.length) {
        diveMaskStart = pt
        $('#diveHint').textContent = 'Select the opposite corner of the private area.'
        return paintDive()
      }
      const [x, y] = diveMaskStart,
        [tx, ty] = pt
      if (Math.abs(x - tx) < 2 || Math.abs(y - ty) < 2) return toast('Choose the opposite corner.')
      const brush = diveShot.getContext('2d')
      brush.fillStyle = '#050709'
      brush.fillRect(
        Math.floor(Math.min(x, tx)) - 2,
        Math.floor(Math.min(y, ty)) - 2,
        Math.ceil(Math.abs(x - tx)) + 5,
        Math.ceil(Math.abs(y - ty)) + 5,
      )
      diveMaskStart = null
      $('#diveHint').textContent = 'Private area hidden. This change lasts for the current frame.'
      $('[data-act=diveMask]').classList.remove('primary')
      return paintDive()
    }
    if (diveMarks.length >= 20) return toast('Use up to 20 markers.')
    diveMarks.push(pt)
    paintDive()
  }
  $('#diveReview').hidden = false
  $('#diveHint').textContent =
    'Still frame · Tap to add a numbered marker. Attach to Vision prepares an unsent draft.'
  $('#diveMediaActions').innerHTML =
    btn('diveMask', 'Hide area', 'Lock') +
    btn('diveBack', 'Undo marker', 'Undo2') +
    btn('diveClear', 'Clear marks', 'Eraser') +
    btn('diveFrame', 'Save frame', 'Save') +
    btn('diveVision', 'Attach to Vision', 'ScanEye', 'primary') +
    btn('diveDiscard', 'Discard', 'Trash2')
  paintDive()
}
function paintDive() {
  const c = $('#diveCanvas')
  if (!c || !diveShot) return
  const ctx = c.getContext('2d'),
    r = Math.max(5, Math.min(c.width, c.height) * 0.024)
  ctx.drawImage(diveShot, 0, 0)
  if (diveMaskStart?.length) {
    ctx.strokeStyle = '#64ffd2'
    ctx.lineWidth = Math.max(1, r * 0.2)
    ctx.strokeRect(diveMaskStart[0] - r, diveMaskStart[1] - r, r * 2, r * 2)
  }
  diveMarks.forEach(([x, y], i) => {
    ctx.beginPath()
    ctx.arc(x, y, r, 0, Math.PI * 2)
    ctx.fillStyle = '#64ffd2'
    ctx.fill()
    ctx.strokeStyle = '#03271d'
    ctx.lineWidth = r * 0.14
    ctx.stroke()
    ctx.fillStyle = '#04231a'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.font = 'bold ' + r + 'px Inter, sans-serif'
    ctx.fillText(String(i + 1), x, y)
  })
}
async function diveAction(a, v) {
  if (a === 'diveToggle') return toggleDive()
  if (a === 'diveSample') {
    if (!VenomDive.active()) toggleDive()
    return VenomDive.fill(diveExamples[Number(v)])
  }
  if (a === 'diveSave') {
    const title = $('#diveTitle').value.trim(),
      body = $('#diveText').value.trim()
    if (!title || !body) throw Error('Enter both a title and a note.')
    const cleaned = title.replace(/[^\p{L}\p{N} _-]/gu, '').trim()
    const name = 'Dive notes/' + (cleaned || 'Note') + '.md'
    const where = $('#diveSaved')
    await api('save', { name, text: '# ' + title + '\n\n' + body + '\n' })
    if (where.isConnected && $('#diveText').value.trim() === body && $('#diveTitle').value.trim() === title)
      where.textContent = 'Saved to Files'
    toast('Saved ' + name)
    await refresh()
    return
  }
  if (a === 'diveImport') return $('#diveInput').click()
  if (a === 'diveShare') return shareDive()
  if (a === 'diveFreeze') {
    const video = $('#diveVideo')
    return freezeDive(video, video.videoWidth, video.videoHeight)
  }
  if (a === 'diveDiscard') return releaseDive()
  if (!diveShot) return
  if (a === 'diveMask') {
    diveMaskStart = diveMaskStart ? null : []
    $('[data-act=diveMask]').classList.toggle('primary', !!diveMaskStart)
    $('#diveHint').textContent = diveMaskStart
      ? 'Select two opposite corners to hide that area permanently in this frame. Tap Hide area again to cancel.'
      : 'Tap to add a numbered marker.'
    return paintDive()
  }
  if (diveMaskStart) throw Error('Finish masking the area or tap Hide area again to cancel.')
  if (a === 'diveClear') {
    diveMarks = []
    return paintDive()
  }
  if (a === 'diveBack') {
    diveMarks.pop()
    return paintDive()
  }
  if (a === 'diveFrame' || a === 'diveVision') {
    const name = 'Dive frames/frame-' + Date.now() + '.jpg',
      t = diveShareId,
      project = p
    const b64 = $('#diveCanvas').toDataURL('image/jpeg', 0.94).split(',')[1]
    const id = await api('save', { name, b64 })
    await refresh()
    if (t !== diveShareId || project !== p) return
    if (a === 'diveFrame') return toast('Frame saved in Files.')
    let text = 'Explain the screen and suggest the next step.'
    if (diveMarks.length)
      text = 'Explain the ' + diveMarks.length + ' numbered marker(s) in this image. What should I do next?'
    selected = [{ id, name }]
    mode = 'Vision'
    parent = 0
    goHome(text)
    if (model === 'local') chooseModel()
    toast('Saved to Files. Review the draft before starting Vision.')
  }
}
window.addEventListener('pagehide', releaseDive)
