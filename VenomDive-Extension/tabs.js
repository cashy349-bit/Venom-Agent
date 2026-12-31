const $ = (q) => document.getElementById(q)
const storeKey = () => ($('profile').value === 'Personal' ? 'sessions' : 'sessions.' + $('profile').value)
let sessions = JSON.parse(localStorage.getItem(storeKey()) || '[]')
function render() {
  $('sessions').replaceChildren()
  sessions.forEach((s, i) => {
    const a = document.createElement('article'),
      t = document.createElement('span')
    t.textContent = s.name + ' · ' + s.urls.length + ' pages'
    const details = document.createElement('small')
    details.textContent = s.urls.map((v) => new URL(v).hostname).join(' · ')
    t.append(details)
    a.append(t)
    for (const op of ['Restore', 'Delete']) {
      let b = document.createElement('button')
      b.textContent = op
      b.onclick = async () => {
        if (op === 'Restore') {
          for (const url of s.urls)
            if (/^https?:\/\//i.test(url)) await chrome.tabs.create({ url, active: false })
        } else {
          sessions.splice(i, 1)
          persist()
        }
      }
      a.append(b)
    }
    $('sessions').append(a)
  })
}
function persist() {
  localStorage.setItem(storeKey(), JSON.stringify(sessions))
  render()
}
async function run(group) {
  const perms = group ? ['tabs', 'tabGroups'] : ['tabs']
  if (!(await chrome.permissions.request({ permissions: perms }))) throw Error('Browser access was declined.')
  const tabs = (await chrome.tabs.query({ currentWindow: true })).filter(
    (t) => /^https?:\/\//i.test(t.url) && !t.incognito,
  )
  if (!tabs.length) throw Error('Open a standard web page first.')
  if (!group) {
    sessions.unshift({
      name: $('name').value.trim() || new Date().toLocaleString(),
      urls: tabs.map((t) => t.url),
    })
    persist()
    $('notice').textContent = 'Session saved.'
    return
  }
  const buckets = new Map()
  for (const tab of tabs.filter((t) => !t.pinned)) {
    let host = new URL(tab.url).hostname
    if (!buckets.has(host)) buckets.set(host, [])
    buckets.get(host).push(tab.id)
  }
  let n = 0
  for (const [title, tabIds] of buckets) {
    if (tabIds.length < 2) continue
    const id = await chrome.tabs.group({ tabIds })
    await chrome.tabGroups.update(id, { title, color: ['cyan', 'green', 'purple', 'blue'][n++ % 4] })
  }
  $('notice').textContent = n + ' groups with at least two tabs each.'
}
for (let id of ['group', 'save'])
  $(id).onclick = () => run(id === 'group').catch((e) => ($('notice').textContent = e.message))
render()

const plans = new Map()
let available = [],
  steps = [],
  running = false
function display() {
  plans.set(storeKey(), steps)
  $('flow').replaceChildren(
    ...steps.map((s, i) => {
      const li = document.createElement('li')
      li.textContent = new URL(s.url).hostname + '   ·   ' + s.cmd
      const b = document.createElement('button')
      b.textContent = 'Remove'
      b.onclick = () => {
        if (!running) {
          steps.splice(i, 1)
          display()
        }
      }
      li.append(b)
      return li
    }),
  )
}
$('profile').onchange = () => {
  sessions = JSON.parse(localStorage.getItem(storeKey()) || '[]')
  render()
  steps = plans.get(storeKey()) || []
  $('progress').textContent = ''
  display()
}
$('load').onclick = async () => {
  try {
    if (!(await chrome.permissions.request({ permissions: ['tabs'] })))
      throw Error('Grant tab access to select tabs.')
    available = (await chrome.tabs.query({ currentWindow: true })).filter(
      (t) => /^https?:\/\//.test(t.url) && !t.incognito,
    )
    $('sites').replaceChildren(
      ...available.map((s, i) => new Option(new URL(s.url).hostname + ' · ' + s.title, i)),
    )
    $('progress').textContent = available.length + ' tabs found'
  } catch (e) {
    $('progress').textContent = e.message
  }
}
$('append').onclick = () => {
  const tab = available[$('sites').value],
    cmd = $('command').value.trim()
  if (!tab || !cmd || running || steps.length >= 8) {
    $('progress').textContent = 'Select a tab and enter a command. Limit of eight steps.'
    return
  }
  steps.push({ id: tab.id, url: tab.url, cmd })
  $('command').value = ''
  display()
}
$('resetFlow').onclick = () => {
  if (!running) {
    steps = []
    display()
    $('progress').textContent = ''
  }
}
$('runFlow').onclick = async () => {
  if (running || !steps.length) return
  running = true
  $('profile').disabled = true
  let owner
  try {
    owner = await chrome.tabs.getCurrent()
    for (const [i, s] of steps.entries()) {
      $('progress').textContent = 'Review step ' + (i + 1) + ' of ' + steps.length
      const latest = await chrome.tabs.get(s.id)
      if (latest.url !== s.url || latest.windowId !== owner.windowId)
        throw Error('The tab changed. Add that step again.')
      await chrome.tabs.update(s.id, { active: true })
      await new Promise((r) => setTimeout(r, 350))
      const ok = await chrome.tabs.sendMessage(
        s.id,
        { op: 'venomStep', cmd: s.cmd, address: s.url },
        { frameId: 0 },
      )
      if (!ok) throw Error('Stopped at step ' + (i + 1) + '. Open VenomDive and review the target.')
    }
    $('progress').textContent = 'All ' + steps.length + ' steps finished.'
  } catch (e) {
    $('progress').textContent = 'Workflow stopped. ' + e.message
  } finally {
    running = false
    $('profile').disabled = false
    if (owner) await chrome.tabs.update(owner.id, { active: true }).catch(() => {})
  }
}
