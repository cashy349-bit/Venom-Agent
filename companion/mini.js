const $ = (x) => document.getElementById(x),
  tg = window.Telegram?.WebApp
tg?.ready()
let key = tg?.initData ? 'Telegram ' + tg.initData : ''
let cursor = null
const session = crypto.randomUUID().slice(0, 6)
async function api(op, extra = {}) {
  const res = await fetch('/companion', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: key },
    body: JSON.stringify({ op, ...extra }),
  })
  const data = await res.json()
  if (!res.ok) throw Error(data.error || 'Connection unavailable')
  return data
}
function safe(fn) {
  return async () => {
    try {
      await fn()
    } catch (e) {
      $('status').textContent = e.message
    }
  }
}
function add(root, tag, txt) {
  let el = document.createElement(tag)
  el.textContent = txt
  $(root).append(el)
  return el
}
let resultVersion = 0
let resultTimer
let feedVersion = 0
async function openResult(id) {
  clearTimeout(resultTimer)
  const version = ++resultVersion
  const result = $('result')
  result.hidden = true
  let first = true
  let delay = 420
  const read = safe(async () => {
    if (version !== resultVersion) return
    if (!first && document.hidden) {
      resultTimer = setTimeout(read, 1400)
      return
    }
    const r = await api('result', { id })
    if (version !== resultVersion) return
    const pending = ['queued', 'running', 'retrying'].includes(r.status)
    result.textContent = r.answer || r.status
    result.hidden = false
    if (first) result.scrollIntoView({ block: 'nearest' })
    if (pending) {
      resultTimer = setTimeout(read, delay)
      delay = Math.min(delay * 1.5, 4000)
    } else if (!first) {
      await refresh()
    }
    first = false
  })
  await read()
}
async function refresh() {
  const version = ++feedVersion
  const data = await api('feed')
  if (version !== feedVersion) return
  $('pair').hidden = true
  $('status').textContent = data.project + ' · Connected'
  $('jobs').replaceChildren()
  $('feed').replaceChildren()
  for (const j of data.jobs) {
    let el = add('jobs', 'button', '#' + j.id + '   ' + j.status.toUpperCase() + '\n' + j.prompt)
    el.onclick = safe(() => openResult(j.id))
  }
  for (const m of data.events || []) add('feed', 'article', m.sender + ' · ' + m.body)
}
$('connect').onclick = safe(async () => {
  key = 'Bearer ' + $('token').value.trim()
  $('token').value = ''
  await refresh()
})
for (let [id, op] of Object.entries({ send: 'submit', hand: 'handoff', clip: 'clip', paste: 'paste' })) {
  $(id).onclick = safe(async () => {
    const r = await api(op, op === 'paste' ? {} : { text: $('prompt').value, requestId: crypto.randomUUID() })
    $('prompt').value = op === 'paste' ? r.text : ''
    await refresh()
  })
}
function pos(e) {
  const r = $('canvas').getBoundingClientRect()
  return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]
}
$('canvas').onpointermove = (e) => (cursor = pos(e))
$('canvas').onclick = (e) => {
  let [x, y] = pos(e),
    text = prompt('Annotation')
  if (text)
    safe(async () => {
      await api('note', { x, y, text, session })
      await draw()
    })()
}
async function draw() {
  const d = await api('room', { point: cursor, session })
  $('canvas').replaceChildren()
  const place = (x, y, t) => {
    const n = add('canvas', 'span', t)
    n.style.left = Math.min(73, x * 100) + '%'
    n.style.top = Math.min(80, y * 100) + '%'
  }
  for (const n of d.notes) {
    const b = JSON.parse(n.body)
    place(b.x, b.y, b.text)
  }
  for (const [k, [x, y]] of Object.entries(d.cursors)) place(x, y, '↖ ' + k)
}
$('refresh').onclick = safe(refresh)
if (key) safe(refresh)()
setInterval(() => {
  if (key && !document.hidden) safe(refresh)()
}, 10000)
setInterval(() => {
  if (key && !document.hidden && $('collab').open) safe(draw)()
}, 1000)

if (new URLSearchParams(location.search).has('tour')) {
  const guide = document.createElement('aside')
  guide.id = 'lesson'
  guide.innerHTML = `<div><img width="29" src="/venom.svg" alt="">Live tour <small>1.3</small></div>
    <strong>11 / 13 <span>Companion</span></strong><i></i>
    <section aria-live="polite"><h2></h2><p></p><code></code></section>`
  document.body.prepend(guide)
  document.body.classList.add('practice')
  const states = [
    [
      'Connect this tab',
      'Paste the device key you copied in Studio. Tap Connect to pair this browser with your practice session.',
      'Keep the device key private.',
    ],
    [
      'Try a mission',
      'Type the command below, then tap Run mission. Under Mission activity, tap the row marked DONE. Tap Refresh if you need to update the list.',
      '/calc 9*9',
    ],
    [
      'Check the result',
      'The companion received the answer from your local agent. Switch back to the first tab and tap Next.',
      '9 × 9 = 81',
    ],
  ]
  let current = -1
  function updateGuide() {
    const done = !$('result').hidden && /^9\s*\*\s*9\s*=\s*81$/.test($('result').textContent.trim())
    const index = done ? 2 : $('pair').hidden ? 1 : 0
    if (index === current) return
    current = index
    guide.dataset.step = index
    ;['h2', 'p', 'code'].forEach((tag, i) => (guide.querySelector(tag).textContent = states[index][i]))
    $('result').style.outline = done ? '2px solid #7ef6c6' : ''
  }
  const observer = new MutationObserver(updateGuide)
  observer.observe($('pair'), { attributes: true, attributeFilter: ['hidden'] })
  observer.observe($('result'), {
    attributes: true,
    attributeFilter: ['hidden'],
    childList: true,
    subtree: true,
  })
  updateGuide()
}
