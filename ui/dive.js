;(() => {
  if (globalThis.VenomDive) return
  let session = null
  const clean = (v) =>
    String(v || '')
      .replace(/\s+/g, ' ')
      .trim()
  const norm = (s) =>
    clean(s)
      .toLowerCase()
      .replace(/[^\p{L}\p{N}]+/gu, ' ')
      .trim()
  const safeLabel = (node) =>
    clean(
      node.getAttribute('aria-label') ||
        Array.from(node.labels || [], (l) => l.textContent).join(' ') ||
        node.getAttribute('placeholder') ||
        node.title ||
        (!field(node) && node.innerText) ||
        node.getAttribute('name'),
    ).slice(0, 90)
  const sensitive = (node) =>
    /pass(word|code)?\b|secret|credentials?|token|card.?number|one.time|otp|cv[vс]|cc-|security.?code|verification.?code|authenticat|private.?key|api.?key|bank.?account|credit.?card|sign.?in|log.?in|pay.?now/i.test(
      [node.name, node.id, node.autocomplete, node.type, safeLabel(node)].join(' '),
    )
  function controls() {
    return Array.from(
      document.querySelectorAll(
        'button,[role="button"],a[href],input,textarea,select,[role="tab"],[role="link"],summary',
      ),
    )
      .filter((n) => {
        if (
          n.disabled ||
          n.hidden ||
          n.readOnly ||
          n.matches('[aria-disabled=true]') ||
          n.closest('[inert],[aria-hidden=true]')
        )
          return false
        if (n.tagName === 'A' && !/^https?:/.test(n.href)) return false
        if (n.tagName === 'INPUT' && !['text', 'search', 'button', 'checkbox', 'radio'].includes(n.type))
          return false
        const b = n.getBoundingClientRect(),
          style = getComputedStyle(n)
        return (
          b.width > 1 &&
          b.height > 1 &&
          style.visibility === 'visible' &&
          style.opacity !== '0' &&
          !sensitive(n) &&
          safeLabel(n)
        )
      })
      .slice(0, 150)
  }
  function field(n) {
    return n.tagName === 'TEXTAREA' || (n.tagName === 'INPUT' && ['text', 'search'].includes(n.type))
  }
  function locate(term, list) {
    let key = norm(term)
    if (!key) throw Error('Name a control or type “targets”.')
    if (/^#\d+$/.test(term) && list[+term.slice(1) - 1]) return list[+term.slice(1) - 1]
    let possible = list.filter((n) => norm(safeLabel(n)) === key)
    if (!possible.length && /^(?:my|the|your|our) /.test(key)) {
      const plain = key.replace(/^(?:my|the|your|our) /, '')
      possible = list.filter((n) => norm(safeLabel(n)) === plain)
    }
    if (!possible.length) possible = list.filter((n) => norm(safeLabel(n)).includes(key))
    if (possible.length > 1) throw Error('Multiple matches. Use Targets and choose the specific control.')
    if (!possible.length)
      throw Error('No visible control named “' + term + '”. Use Targets to see available names.')
    return possible[0]
  }
  function matchWords(command, nodes) {
    const skip = new Set(
      'a an the and that in to on for i me my your our this can where how do could would find see look show please is are should want need tell you get take there button control of create write make access type into enter'.split(
        ' ',
      ),
    )
    const words = norm(command)
      .split(' ')
      .filter((w) => !skip.has(w) && w.length > 1)
    if (!words.length) return
    const ranked = nodes
      .map((n) => {
        const label = norm(safeLabel(n)),
          parts = label.split(' ')
        const overlap = words.filter((w) => parts.includes(w)).length
        return { n, score: overlap ? (2 * overlap) / (words.length + parts.length) : 0 }
      })
      .sort((a, b) => b.score - a.score)
    if (ranked.length && ranked[0].score >= 0.65 && (!ranked[1] || ranked[1].score < ranked[0].score))
      return ranked[0].n
  }
  function destination(n) {
    return JSON.stringify([
      n.href,
      n.form?.action,
      n.formAction,
      n.type,
      n.getAttribute('data-act'),
      n.getAttribute('data-v'),
    ])
  }
  function put(node, text) {
    if (text.length > 2000) throw Error('Enter up to 2,000 characters.')
    const proto = node.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype
    node.focus({ preventScroll: true })
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(node, text)
    node.dispatchEvent(new Event('input', { bubbles: true }))
    node.dispatchEvent(new Event('change', { bubbles: true }))
  }
  const css = `
 :host{all:initial;color-scheme:dark}
 *{box-sizing:border-box}button,input{font:inherit;color:inherit}
 button{cursor:pointer;border:0;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:7px 10px;background:#1e2833;color:#cdd9e4}
 button:hover{background:#2b3848;color:#fff}button:focus-visible{outline:2px solid #79f3c7}button:disabled{opacity:.4;cursor:default}
 [hidden]{display:none!important}
 .dock{color:#edf7f8;position:fixed;right:22px;bottom:22px;z-index:2147483647;line-height:1.45;font-family:Inter,system-ui,sans-serif;font-size:13px;width:min(438px,calc(100vw - 28px));background:linear-gradient(138deg,#112627f7,#101821fa 56%,#181a27f7);padding:13px;box-shadow:0 18px 70px #0008,0 0 0 3px #80ffd309,inset 0 0 28px #62d1c405;border:1px solid #4a6569;border-radius:20px;backdrop-filter:blur(24px);pointer-events:auto;max-height:91dvh;overflow:auto}
 .dock.small{width:max-content;max-width:95vw;padding:5px 9px}.small .under,.small .hd .hideSmall{display:none}
 .hd,.entry,.bar,.action{display:flex;align-items:center;gap:6px}.hd{touch-action:none;cursor:move;user-select:none}.hd b{color:#f2fffe;font-size:14px;letter-spacing:-.35px}.hd small{color:#91abae;font-size:11px;margin-left:6px}
 .gem{width:24px;height:24px;margin:0 3px 0 1px;flex-shrink:0;border-radius:100%;background:radial-gradient(circle at 70% 23%,#ecfff6,#6af9bf 13%,#104538 44%,#1b3147 60%,#8b9fff 84%);box-shadow:0 0 13px #4effbf46}
 .hd button,.bar button{background:#ffffff08;color:#acbfcc;font-size:12px;padding:5px 8px}.hd button:hover,.bar button:hover{color:white;background:#36414d}
 .bar{margin-top:10px;flex-wrap:wrap}.push{margin-left:auto}
 .entry{background:#081015;border:1px solid #31434b;border-radius:14px;padding:6px;margin-top:11px}
 input{outline:none;border:none;background:none;padding:8px 6px;flex:1;min-width:20px;font-size:14px}
 input::placeholder{color:#93a5b1;opacity:1}
 .entry button{width:33px;height:33px;flex:none}.run,.yes{background:#78f4bd;color:#06261b;font-weight:650}.run:hover,.yes:hover{background:#b3ffdb;color:#051914}
 .msg{color:#b7cbd2;margin:10px 3px 0;font-size:12px;white-space:pre-wrap;max-height:26vh;overflow:auto;word-break:break-word}
 .action{margin-top:10px;flex-wrap:wrap}.stop{color:#ffadb0!important;background:#52293460!important}
 .panel{padding:4px 0;max-height:32vh;overflow:auto}
 .panel button{width:100%;text-align:left;justify-content:flex-start;margin:2px 0;overflow-wrap:anywhere}
 .panel p{color:#c6d5dc;font-size:12px;line-height:1.5;white-space:pre-wrap;margin:5px 0;overflow-wrap:anywhere}
 .box{position:fixed;pointer-events:none;border-radius:9px;border:2px solid #6affc2;box-shadow:0 0 0 3px #0b1417a6,0 0 24px #59ffbc80;background:#60ffb211;z-index:2147483646}
 .box b{position:absolute;left:-1px;top:-29px;color:#05221c;background:#83ffce;border-radius:6px;padding:4px 8px;white-space:nowrap;font:600 12px system-ui;max-width:230px;overflow:hidden;text-overflow:ellipsis}
 .box.low b{top:calc(100% + 4px)}
 .hot{background:#73354a;color:#ffbccf}
 @media(max-width:530px){.dock{bottom:12px;right:14px;padding:10px}.hd small{display:none}.hd button{padding:5px 6px}.bar{gap:4px}.bar button{padding:6px}input{font-size:16px}.entry{padding:4px}}
 `
  function toggle(hooks = {}) {
    if (session) {
      session.stop()
      return
    }
    const host = document.createElement('div')
    host.setAttribute('data-venom-dive', '')
    host.style.cssText =
      'all:initial;position:fixed;inset:0;pointer-events:none;z-index:2147483646;display:block'
    const sh = host.attachShadow({ mode: 'closed' })
    const style = new CSSStyleSheet()
    style.replaceSync(css)
    sh.adoptedStyleSheets = [style]
    sh.innerHTML = `<div class="box" hidden><b></b></div><section class="dock" aria-label="VenomDive" role="region">
   <div class="hd"><span class="gem"></span><b>VenomDive</b><small class="hideSmall">Current tab</small><span class="push"></span><button class="pause hideSmall">Pause</button><button class="mini" title="Minimize">−</button><button class="stop" title="Stop session">Stop</button></div>
   <div class="under">
    <div class="msg" aria-live="polite"></div>
    <div class="panel" hidden></div>
    <div class="action" hidden><button class="yes">Confirm</button><button class="no">Cancel</button></div>
    <div class="entry"><input maxlength="2100" aria-label="Dive command" spellcheck="false" placeholder="Show, click, type, scroll…" autocomplete="off"><button class="mic" aria-label="Dictate" title="Voice command"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" width="19" height="19"><rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2m-7 9v3m-4 0h8"/></svg></button><button class="run" aria-label="Run command" title="Run command">↑</button></div>
    <div class="bar"><button class="targets">Targets</button><button class="undo">Undo text</button><button class="log">History</button><button class="guide">Guide</button><button class="help push">Help</button></div>
   </div></section>`
    document.documentElement.append(host)
    const $ = (s) => sh.querySelector(s),
      input = $('input'),
      panel = $('.panel'),
      box = $('.box'),
      dock = $('.dock'),
      msg = $('.msg')
    let marked = null,
      previous = null,
      confirmAction = null,
      voice = null,
      paused = false,
      lastEsc = -1e5,
      drag = null,
      live = true,
      token = 0,
      history = [],
      frame,
      queue = [],
      speaking = false
    let selection = ''
    const controller = new AbortController()
    const listen = (obj, event, fn, capture = false) =>
      obj.addEventListener(event, fn, { signal: controller.signal, capture })
    listen(document, 'selectionchange', () => {
      if (document.activeElement?.matches('input,textarea,[contenteditable]')) return
      const selected = window.getSelection()?.toString().trim()
      if (selected && document.activeElement !== host) selection = selected.slice(0, 2500)
    })
    if (!document.activeElement?.matches('input,textarea,[contenteditable]'))
      selection = window.getSelection()?.toString().trim().slice(0, 2500) || ''
    let teach = '',
      pathNodes = [],
      pathTime = 0,
      heading = -1,
      remoteDone = null
    const aliases = new Map(),
      known = new Map()
    const art = document.createElement('canvas')
    art.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none'
    sh.prepend(art)
    function reset13() {
      if (remoteDone) {
        remoteDone(false)
        remoteDone = null
      }
      teach = ''
      pathNodes = []
      art.width = 1
      art.height = 1
    }
    const recordControl = (term, n) => {
      known.set(norm(term), { id: n.id, name: n.name, label: safeLabel(n), tag: n.tagName })
      return n
    }
    function resolve13(term, nodes) {
      const learned = aliases.get(norm(term))
      if (learned) {
        const matches = nodes.filter((n) => norm(safeLabel(n)) === learned)
        if (matches.length === 1) return matches[0]
        if (matches.length > 1) throw Error('Multiple matches. Teach the label again.')
      }
      return locate(term, nodes)
    }
    function adaptive(term, kind, value) {
      const nodes = controls().filter((x) => kind !== 'type' || field(x))
      let n
      try {
        n = resolve13(term, nodes)
      } catch (e) {
        if (!e.message.startsWith('No visible control')) throw e
        const old = known.get(norm(term)),
          words = norm(old?.label || term)
            .split(' ')
            .filter((w) => w.length > 2)
        const scored = nodes
          .map((x) => {
            let score = norm(safeLabel(x))
              .split(' ')
              .filter((w) => words.includes(w)).length
            if (x.tagName === old?.tag && ((old.id && old.id === x.id) || (old.name && old.name === x.name)))
              score += 10
            return { x, score }
          })
          .filter((r) => r.score > 0)
          .sort((a, b) => b.score - a.score)
          .slice(0, 5)
        if (!scored.length) throw e
        say('The label changed. Choose a replacement for “' + term + '” or press Esc.')
        return list(
          scored.map((r) => safeLabel(r.x)),
          (i) => {
            const pick = scored[i].x
            if (!controls().includes(pick)) throw Error('Page changed. Try again.')
            hide()
            aliases.set(norm(term), norm(safeLabel(pick)))
            propose(recordControl(term, pick), kind, value)
          },
        )
      }
      propose(recordControl(term, n), kind, value)
    }
    listen(
      document,
      'click',
      (e) => {
        if (!teach || !e.isTrusted || e.composedPath().includes(host)) return
        e.preventDefault()
        e.stopImmediatePropagation()
        const n = controls().find((n) => e.composedPath().includes(n))
        if (!n) return say('Choose a visible plain control or cancel with Escape.')
        const label = teach
        teach = ''
        const title = safeLabel(n)
        focus(n)
        ask(
          'Use “' + title + '” when you say “' + label + '” in this session?',
          () => {
            if (!controls().includes(n) || safeLabel(n) !== title) throw Error('The control changed.')
            aliases.set(norm(label), norm(title))
            recordControl(label, n)
            finish('Learned ' + label + ' → ' + title)
          },
          'Remember',
        )
      },
      true,
    )
    function drawRoute() {
      if (!pathNodes.length) return
      if (pathNodes.some((n) => !n.isConnected)) {
        cancel()
        say('The preview target changed.')
        return
      }
      if (art.width !== innerWidth || art.height !== innerHeight) {
        art.width = innerWidth
        art.height = innerHeight
      }
      const ctx = art.getContext('2d'),
        pts = pathNodes.map((n) => {
          let b = n.getBoundingClientRect()
          return [b.x + b.width / 2, b.y + b.height / 2]
        })
      ctx.clearRect(0, 0, innerWidth, innerHeight)
      const origin = [Math.max(28, innerWidth * 0.5), Math.max(40, innerHeight * 0.6)]
      ctx.beginPath()
      ctx.moveTo(...origin)
      for (const v of pts) ctx.lineTo(...v)
      ctx.lineWidth = 2
      ctx.strokeStyle = '#37eec4'
      ctx.setLineDash([6, 4])
      ctx.stroke()
      ctx.setLineDash([])
      pts.forEach(([x, y], i) => {
        ctx.fillStyle = '#163831'
        ctx.beginPath()
        ctx.arc(x, y, 14, 0, 7)
        ctx.fill()
        ctx.stroke()
        ctx.font = 'bold 14px system-ui'
        ctx.textAlign = 'center'
        ctx.fillStyle = '#fff'
        ctx.fillText(i + 1, x, y + 5)
      })
      const pos = matchMedia('(prefers-reduced-motion: reduce)').matches
        ? pts.length - 0.001
        : ((performance.now() - pathTime) / 1060) % pts.length
      const i = Math.floor(pos),
        t = 1 - (1 - pos + i) ** 3,
        [a, b] = pts[i - 1] || origin,
        [x, y] = pts[i]
      ctx.save()
      ctx.translate(a + t * (x - a), b + t * (y - b))
      ctx.fillStyle = 'white'
      ctx.strokeStyle = '#0e443a'
      ctx.beginPath()
      ctx.moveTo(0, 0)
      ctx.lineTo(5, 25)
      ctx.lineTo(11, 15)
      ctx.lineTo(22, 14)
      ctx.closePath()
      ctx.fill()
      ctx.stroke()
      ctx.restore()
    }
    function ghost(path) {
      const names = path.split(/\s+then\s+|\s*→\s*/i)
      if (names.length > 8) throw Error('Preview up to eight controls.')
      const nodes = controls()
      pathNodes = names.map((x) =>
        resolve13(x.replace(/^(?:click|show|open|press|tap)\s+|^type .+ into /i, ''), nodes),
      )
      pathTime = performance.now()
      focus(pathNodes[0])
      say(
        'Preview only · ' +
          pathNodes.map((n, i) => i + 1 + '. ' + safeLabel(n)).join(' → ') +
          '. Esc clears it.',
      )
    }
    async function wait13(term) {
      const version = token,
        until = performance.now() + 15000
      let previous,
        stable = 0
      say('Waiting for ' + term + '… Esc cancels.')
      while (live && token === version && performance.now() < until) {
        const busy = Array.from(
          document.querySelectorAll(
            '[aria-busy=true],[role=progressbar],progress:not([value]),.loading,.spinner',
          ),
        ).some((x) => x.getClientRects().length && getComputedStyle(x).visibility !== 'hidden')
        let target
        if (/^ready$/i.test(term)) target = document.body
        else
          try {
            target = resolve13(term, controls())
          } catch {}
        if (!busy && document.readyState !== 'loading' && target) {
          stable = target === previous ? stable + 1 : 1
          previous = target
          if (stable >= 3) return finish('Ready · ' + term)
        } else stable = 0
        await new Promise((r) => setTimeout(r, 130))
      }
      if (token === version && live) throw Error('Timed out waiting for ' + term + '.')
    }
    function landmarks(next) {
      const els = Array.from(
        document.querySelectorAll(
          'h1,h2,h3,h4,h5,h6,[role=heading],main,header,nav,aside,footer,[role=navigation]',
        ),
      )
        .filter(
          (n) =>
            n.getClientRects().length &&
            !n.closest('[aria-hidden=true]') &&
            (!next || n.matches('h1,h2,h3,h4,h5,h6,[role=heading]')),
        )
        .slice(0, 90)
      if (!els.length) throw Error('No visible headings or landmarks.')
      const label = (n) =>
        n.tagName.toLowerCase() + ' · ' + clean(n.getAttribute('aria-label') || n.innerText).slice(0, 84)
      function visit(n) {
        focus(n)
        if (!n.hasAttribute('tabindex')) {
          n.setAttribute('tabindex', '-1')
          n.addEventListener('blur', () => n.removeAttribute('tabindex'), { once: true })
        }
        n.focus({ preventScroll: true })
        finish(label(n))
      }
      if (next) {
        heading = (heading + 1) % els.length
        return visit(els[heading])
      }
      say('Choose an area to focus.')
      list(els.map(label), (i) => visit(els[i]))
    }
    function workbook(rows) {
      const esc = (s) =>
        s
          .replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '')
          .replaceAll('&', '&amp;')
          .replaceAll('<', '&lt;')
          .replaceAll('>', '&gt;')
      const col = (n) =>
        n > 26
          ? col(Math.floor((n - 1) / 26)) + String.fromCharCode(65 + ((n - 1) % 26))
          : String.fromCharCode(n + 64)
      const lines = rows
        .map(
          (row, i) =>
            '<row r="' +
            (i + 1) +
            '">' +
            row
              .map(
                (v, j) =>
                  '<c r="' +
                  col(j + 1) +
                  (i + 1) +
                  '" t="inlineStr"><is><t xml:space="preserve">' +
                  esc(v) +
                  '</t></is></c>',
              )
              .join('') +
            '</row>',
        )
        .join('')
      const schema = 'http://schemas.openxmlformats.org/',
        ss = schema + 'spreadsheetml/2006/main',
        rel = schema + 'officeDocument/2006/relationships'
      const link = (kind, file) =>
        '<Relationships xmlns="' +
        schema +
        'package/2006/relationships"><Relationship Id="rId1" Type="' +
        rel +
        '/' +
        kind +
        '" Target="' +
        file +
        '"/></Relationships>'
      const parts = {
        '[Content_Types].xml':
          '<Types xmlns="' +
          schema +
          'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>',
        '_rels/.rels': link('officeDocument', 'xl/workbook.xml'),
        'xl/workbook.xml':
          '<workbook xmlns="' +
          ss +
          '" xmlns:r="' +
          rel +
          '"><sheets><sheet name="VenomDive" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': link('worksheet', 'worksheets/sheet1.xml'),
        'xl/worksheets/sheet1.xml':
          '<worksheet xmlns="' + ss + '"><sheetData>' + lines + '</sheetData></worksheet>',
      }
      const enc = new TextEncoder(),
        u = (v) => [v & 255, (v >>> 8) & 255],
        w = (v) => [...u(v), ...u(v >>> 16)],
        central = [],
        chunks = []
      let offset = 0
      for (const [file, xml] of Object.entries(parts)) {
        const name = enc.encode(file),
          data = enc.encode(xml)
        let c = 0xffffffff
        for (const b of data) {
          c ^= b
          for (let j = 0; j < 8; j++) c = (c >>> 1) ^ (c & 1 ? 0xedb88320 : 0)
        }
        const meta = [
          ...u(20),
          ...u(0),
          ...u(0),
          ...u(0),
          ...u(33),
          ...w(~c),
          ...w(data.length),
          ...w(data.length),
          ...u(name.length),
          ...u(0),
        ]
        const entry = Uint8Array.from([...w(0x04034b50), ...meta, ...name])
        central.push(
          ...w(0x02014b50),
          ...u(20),
          ...meta,
          ...u(0),
          ...u(0),
          ...u(0),
          ...w(0),
          ...w(offset),
          ...name,
        )
        chunks.push(entry, data)
        offset += entry.length + data.length
      }
      const count = Object.keys(parts).length
      return new Blob(
        [
          ...chunks,
          Uint8Array.from(central),
          Uint8Array.from([
            ...w(0x06054b50),
            ...u(0),
            ...u(0),
            ...u(count),
            ...u(count),
            ...w(central.length),
            ...w(offset),
            ...u(0),
          ]),
        ],
        { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' },
      )
    }
    function sheet13(idx) {
      const tables = Array.from(document.querySelectorAll('table')).filter((t) => t.getClientRects().length)
      if (!tables.length) throw Error('No visible HTML table.')
      if (!idx && tables.length > 1) {
        say('Choose a table to export.')
        return list(
          tables.map(
            (t, i) => i + 1 + '. ' + clean(t.caption?.innerText || t.rows[0]?.innerText).slice(0, 80),
          ),
          (i) => sheet13(i + 1),
        )
      }
      const t = tables[(idx || 1) - 1]
      if (!t || t.rows.length > 3000) throw Error('Choose a table with up to 3,000 rows.')
      let length = 0
      const rows = Array.from(t.rows)
        .filter((n) => n.getClientRects().length)
        .map((r) =>
          Array.from(r.cells)
            .filter((n) => n.getClientRects().length)
            .map((n) => {
              const s = n.innerText.slice(0, 32767)
              length += s.length
              if (length > 2500000) throw Error('Choose a smaller table.')
              return s
            }),
        )
      ask(
        'Export ' + rows.length + ' visible rows as plain text cells?\n' + rows[0]?.join(' · ').slice(0, 180),
        () => {
          const a = document.createElement('a'),
            url = URL.createObjectURL(workbook(rows))
          a.href = url
          a.download = 'VenomDive-table.xlsx'
          a.click()
          setTimeout(() => URL.revokeObjectURL(url), 20000)
          finish('Workbook prepared.')
        },
        'Download XLSX',
      )
    }
    function say(text, save = false) {
      msg.textContent = text
      if (save) history = [new Date().toLocaleTimeString() + '   ' + text, ...history].slice(0, 20)
    }
    function hide() {
      confirmAction = null
      $('.action').hidden = true
      panel.hidden = true
      panel.replaceChildren()
    }
    function cancel() {
      reset13()
      token++
      hide()
      marked = null
      box.hidden = true
      queue = []
      if (voice) {
        voice.abort()
        voice = null
      }
      if (speaking) {
        window.speechSynthesis?.cancel()
        speaking = false
      }
      hooks.cancel?.()
    }
    function stop() {
      if (!live) return
      restoreText()
      tape = []
      live = false
      cancel()
      previous = null
      controller.abort()
      cancelAnimationFrame(frame)
      host.remove()
      session = null
      hooks.stop?.()
    }
    function status() {
      drawRoute()
      if (!live) return
      if (marked) {
        let b = marked.getBoundingClientRect()
        if (!marked.isConnected || !b.width || !b.height) {
          marked = null
          box.hidden = true
        } else {
          box.hidden = false
          box.classList.toggle('low', b.y < 34)
          Object.assign(box.style, {
            left: b.left - 4 + 'px',
            top: b.top - 4 + 'px',
            width: b.width + 8 + 'px',
            height: b.height + 8 + 'px',
          })
        }
      }
      frame = requestAnimationFrame(status)
    }
    function focus(n) {
      n.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' })
      marked = n
      box.querySelector('b').textContent = safeLabel(n)
      let b = n.getBoundingClientRect(),
        d = dock.getBoundingClientRect()
      if (!(b.x > d.right || b.right < d.x || b.y > d.bottom || b.bottom < d.y)) {
        Object.assign(dock.style, {
          top: b.y > innerHeight / 2 ? '12px' : 'auto',
          bottom: b.y > innerHeight / 2 ? 'auto' : '12px',
        })
      }
    }
    function ask(note, fn, label = 'Confirm') {
      hide()
      say(note)
      msg.scrollTop = 0
      confirmAction = fn
      $('.yes').textContent = label
      $('.action').hidden = false
    }
    function list(items, fn) {
      panel.hidden = false
      for (const [n, title] of items.entries()) {
        let el = document.createElement('button')
        el.textContent = title
        el.onclick = () => {
          if (!paused) guard(() => fn(n))
        }
        panel.append(el)
      }
    }
    function guard(fn) {
      const current = token
      Promise.resolve()
        .then(fn)
        .catch((e) => {
          if (!live || current !== token) return
          cancel()
          say(e.message || String(e), true)
        })
    }
    function finish(text) {
      hide()
      say(text, true)
      if (!queue.length && remoteDone) {
        remoteDone(true)
        remoteDone = null
      }
      if (queue.length && !paused) {
        const id = token
        setTimeout(() => {
          if (id === token && live && !paused) guard(() => step(queue.shift()))
        }, 480)
      }
    }
    function change(n, value) {
      const old = n.value
      if (old.length > 2000 || value.length > 2000)
        throw Error('Use a field with at most 2,000 characters so undo stays available.')
      if (n.maxLength >= 0 && value.length > n.maxLength) throw Error('This value is too long for the field.')
      put(n, value)
      rememberAction('Type ' + value + ' into ' + safeLabel(n))
      previous = { node: n, old, applied: value }
      if (n.value !== value) throw Error('The page changed the value. Check the field.')
      finish('Updated ' + safeLabel(n) + '. Review it before submitting.')
    }
    function propose(n, kind, value) {
      if (!n || !n.isConnected || sensitive(n)) throw Error('That control is no longer available.')
      const title = safeLabel(n),
        url = location.href,
        actionTarget = destination(n)
      focus(n)
      if (kind === 'show') return finish('Highlighted ' + title + '.')
      const action =
        kind === 'type'
          ? 'Replace the text in “' + title + '” with\n' + value
          : 'Click “' + title + '” on ' + location.hostname + '?'
      const prev = kind === 'type' ? n.value : null
      ask(
        action,
        () => {
          if (
            location.href !== url ||
            destination(n) !== actionTarget ||
            !controls().includes(n) ||
            safeLabel(n) !== title ||
            (kind === 'type' && (!field(n) || n.value !== prev))
          )
            throw Error('The page changed. Select the target again.')
          let b = n.getBoundingClientRect()
          let hit = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2)
          if (hit !== n && !n.contains(hit))
            throw Error('The control is covered or off-screen. Move the panel or scroll and try again.')
          if (kind === 'type') return change(n, value)
          rememberAction('Click ' + title)
          n.click()
          finish('Clicked ' + title + '.')
        },
        kind === 'type' ? 'Replace text' : 'Click once',
      )
    }
    function targetList() {
      cancel()
      if (paused) return say('Resume to select targets.')
      const nodes = controls()
      say(nodes.length + ' available controls. Select one to highlight it.')
      list(
        nodes.map((n, i) => '#' + (i + 1) + '   ' + safeLabel(n)),
        (i) => {
          hide()
          propose(nodes[i], 'show')
          input.value = 'Click #' + (i + 1)
          input.focus()
        },
      )
    }
    function pause() {
      paused = !paused
      cancel()
      $('.pause').textContent = paused ? 'Resume' : 'Pause'
      input.disabled = paused
      $('.run').disabled = paused
      $('.mic').disabled = paused
      say(paused ? 'Paused. Pending actions cleared.' : 'Ready. Type or speak a new command.', true)
    }
    function help() {
      cancel()
      say('Try a command. Separate steps with “then”.')
      list(
        [
          'Show ' + (safeLabel(controls()[0] || document.body) || 'Search'),
          'Click Save',
          'Type hello into Title',
          'Scroll down',
          'Read selection',
          'Find settings',
          'Ghost Search then Save',
          'Teach Publish',
          'Wait ready',
          'Wait for Search',
          'Export table',
          'Landmarks',
          'Next heading',
          'Targets',
          'Record',
          'End record',
          'Replay',
          'Translate es',
          'Original',
          ...(hooks.tabs ? ['Tabs'] : []),
          ...(hooks.run ? ['Run /brief'] : []),
        ],
        (i) => {
          input.value = panel.children[i].textContent
          hide()
          input.focus()
        },
      )
    }
    let recording = false,
      tape = [],
      translated = []
    const restoreText = () => {
      for (const [n, before, after] of translated) {
        if (n.isConnected && n.nodeValue === after) n.nodeValue = before
      }
      translated = []
    }
    async function translatePage(language) {
      restoreText()
      const rows = Array.from(document.querySelectorAll('p,span,button,h1,h2,h3,a,li,label,th'))
        .filter(
          (n) =>
            n.childNodes.length === 1 &&
            n.firstChild.nodeType === 3 &&
            n.innerText?.trim() &&
            !n.closest('[contenteditable]') &&
            !sensitive(n),
        )
        .slice(0, 100)
      const keys = [
        'home',
        'search',
        'files',
        'about',
        'help',
        'save',
        'cancel',
        'next',
        'previous',
        'settings',
        'send',
        'news',
        'contact',
        'products',
        'price',
        'title',
        'preview',
        'submit',
        'welcome',
        'account',
        'menu',
        'note',
      ]
      const values = {
        es: 'Inicio|Buscar|Archivos|Acerca de|Ayuda|Guardar|Cancelar|Siguiente|Anterior|Ajustes|Enviar|Noticias|Contacto|Productos|Precio|Título|Vista previa|Enviar|Bienvenido|Cuenta|Menú|Nota',
        fr: 'Accueil|Rechercher|Fichiers|À propos|Aide|Enregistrer|Annuler|Suivant|Précédent|Paramètres|Envoyer|Actualités|Contact|Produits|Prix|Titre|Aperçu|Soumettre|Bienvenue|Compte|Menu|Note',
        hi: 'होम|खोजें|फ़ाइलें|परिचय|सहायता|सहेजें|रद्द करें|अगला|पिछला|सेटिंग|भेजें|समाचार|संपर्क|उत्पाद|कीमत|शीर्षक|पूर्वावलोकन|जमा करें|स्वागत|खाता|मेन्यू|नोट',
      }
      const version = token
      let translator
      try {
        if (globalThis.Translator)
          translator = await Translator.create({
            sourceLanguage: document.documentElement.lang.split('-')[0] || 'en',
            targetLanguage: language,
          })
      } catch {}
      try {
        for (const n of rows) {
          if (!live || token !== version) return
          const node = n.firstChild
          if (!node?.nodeValue) continue
          const prev = node.nodeValue,
            word = prev.trim()
          const replacement = translator
            ? await translator.translate(word)
            : values[language]?.split('|')[keys.indexOf(word.toLowerCase())]
          if (replacement && token === version && live && node.nodeValue === prev) {
            node.nodeValue = replacement
            translated.push([node, prev, replacement])
          }
        }
        if (token === version && live)
          finish(
            translated.length +
              ' translations · ' +
              (translator ? 'browser model' : 'built-in UI dictionary') +
              '. Type Original to restore.',
          )
      } finally {
        translator?.destroy()
      }
    }
    function rememberAction(cmd) {
      if (recording && tape.length < 8) tape.push(cmd)
    }
    async function step(raw) {
      if (typeof raw === 'object' && raw) {
        if (!raw.target.isConnected || safeLabel(raw.target) !== raw.label || raw.target.value !== raw.prev)
          throw Error('Form changed. Review fields again.')
        return propose(raw.target, 'type', raw.value)
      }

      let command = clean(raw),
        m
      if (!command || paused || !live) return
      if ((m = command.match(/^(?:ghost|path) (.+)/i))) return ghost(m[1])
      if ((m = command.match(/^teach (.+)$/i))) {
        teach = m[1]
        return say(
          'Select the control for “' + teach + '”. This captures the label for this session. Esc cancels.',
        )
      }
      if ((m = command.match(/^wait (?:for )?(.+)$/i))) return wait13(m[1])
      if ((m = command.match(/^(?:export table|excel)(?: (\d+))?$/i))) return sheet13(Number(m[1]) || 0)
      if (/^landmarks$/i.test(command)) return landmarks(false)
      if (/^next heading$/i.test(command)) return landmarks(true)
      if (/^record$/i.test(command)) {
        recording = true
        tape = []
        return finish('Recording up to eight reviewed commands in memory. Use End record to finish.')
      }
      if (/^end record$/i.test(command)) {
        recording = false
        return finish(tape.length + ' commands ready. Type Replay.')
      }
      if (/^replay$/i.test(command)) {
        recording = false
        if (!tape.length) throw Error('Record a sequence in this session first.')
        return ask(
          'Replay the following actions?\n' + tape.join('\n'),
          () => {
            queue = tape.slice()
            finish('Reviewing replay.')
          },
          'Replay',
        )
      }
      if (/^original$/i.test(command)) {
        restoreText()
        return finish('Original page text restored.')
      }
      if ((m = command.match(/^translate ([a-z]{2})$/i))) return translatePage(m[1].toLowerCase())
      if (/^tabs$/i.test(command) && hooks.tabs) {
        await hooks.tabs()
        return finish('Opened the tab manager.')
      }
      if (/^fill /i.test(command)) {
        const pairs = Object.entries(JSON.parse(raw.replace(/^fill\s+/i, '')))
        if (!pairs.length || pairs.length > 8) throw Error('Choose one to eight named fields.')
        const nodes = controls().filter(field)
        const edits = pairs.map(([label, value]) => {
          const target = locate(label, nodes)
          return { target, prev: target.value, label: safeLabel(target), value: String(value) }
        })
        if (new Set(edits.map((o) => o.target)).size !== edits.length)
          throw Error('Use distinct field names.')
        return ask(
          'Review this form, one edit at a time?\n' + pairs.map(([k, v]) => k + ' → ' + v).join('\n'),
          () => {
            queue = edits
            finish('Checking the first field.')
          },
          'Review form',
        )
      }

      if (/^stop$/i.test(command)) return stop()
      if (/^pause$/i.test(command)) return pause()
      if (/^targets?$/i.test(command)) return targetList()
      if (/^help$/i.test(command)) return help()
      if (/^undo( text)?$/i.test(command)) {
        const last = previous
        if (!last || !last.node.isConnected || sensitive(last.node) || last.node.value !== last.applied)
          throw Error('There is no unchanged text edit to undo.')
        return propose(last.node, 'type', last.old)
      }
      if ((m = command.match(/^(?:click|tap|press|open|show|point to|highlight|locate)\s+(.+)/i))) {
        const kind = /^(?:click|tap|press|open) /i.test(command) ? 'click' : 'show'
        return adaptive(m[1], kind)
      }
      if ((m = command.match(/^(?:type|write|enter) (.+) (?:into|in) (.+)$/i))) {
        return adaptive(m[2], 'type', m[1])
      }
      if ((m = command.match(/^scroll (?:to )?(down|up|top|bottom)$/i))) {
        const target = hooks.scroller?.() || document.scrollingElement
        if (!target) throw Error('No scrolling area found.')
        const dir = m[1].toLowerCase()
        target.scrollTo({
          top:
            dir === 'top'
              ? 0
              : dir === 'bottom'
                ? target.scrollHeight
                : target.scrollTop + target.clientHeight * (dir === 'up' ? -0.7 : 0.7),
          behavior: 'smooth',
        })
        return finish('Scroll ' + dir + ' requested.')
      }
      if ((m = command.match(/^find (.+)$/i))) {
        const matched = matchWords(m[1], controls())
        if (matched) return propose(matched, 'show')
        const scope = hooks.scroller?.() || document.body
        const list = scope.querySelectorAll('h1,h2,h3,h4,p,li,th,td,label,a,button,pre,strong,article')
        const node = Array.from(list).find(
          (n) => n.getClientRects().length && norm(n.innerText).includes(norm(m[1])),
        )
        if (!node) throw Error('Text not found in visible page sections.')
        focus(node)
        return finish('Found “' + m[1] + '”.')
      }
      if (/^read (?:the )?selection$/i.test(command)) {
        const text = selection
        if (!text || !window.speechSynthesis)
          throw Error('Select page text and use a browser with speech playback.')
        let u = new SpeechSynthesisUtterance(text.slice(0, 2500))
        u.onend = () => {
          speaking = false
        }
        window.speechSynthesis.speak(u)
        speaking = true
        return finish('Reading the selection.')
      }
      if (hooks.run && /^run /i.test(command)) {
        const current = token,
          chosen = hooks.model()
        return ask(
          'Start an Agent mission with ' + chosen + '?\n' + command.slice(4),
          async () => {
            if (hooks.model() !== chosen) throw Error('The selected model changed. Review the mission again.')
            await hooks.run(command.slice(4))
            if (live && current === token) finish('Mission sent to Activity.')
          },
          'Start mission',
        )
      }
      const matched = matchWords(command, controls())
      if (matched) return propose(matched, 'show')
      if (hooks.guide) {
        const chosen = hooks.model()
        if (chosen === 'local')
          throw Error('Try “Show Files” or select a language model on the VenomDive page for guidance.')
        const nodes = controls()
            .filter((n) => !n.classList.contains('rec') && n.dataset.act !== 'job')
            .slice(0, 45),
          labels = nodes.map(safeLabel)
        const run = token
        return ask(
          'Ask ' +
            chosen +
            ' for guidance? The question and these labels will be sent and saved in Activity.\n' +
            command +
            '\n\n' +
            labels.map((l, i) => i + 1 + '. ' + l).join('\n'),
          async () => {
            say('Matching your request to visible controls…')
            let idx
            try {
              idx = await hooks.guide(command, labels, chosen)
            } catch (e) {
              if (run !== token || !live) return
              throw e
            }
            if (run !== token || !live) return
            if (
              !Number.isInteger(idx) ||
              idx < 0 ||
              idx >= nodes.length ||
              !nodes[idx].isConnected ||
              safeLabel(nodes[idx]) !== labels[idx]
            )
              throw Error('No stable match. Try “Targets”.')
            propose(nodes[idx], 'show')
          },
          'Ask for guidance',
        )
      }
      throw Error('Try “Show Save”, “Click Search”, “Type hello into Title” or “Scroll down”.')
    }
    function send() {
      if (paused) return
      const v = input.value.trim()
      if (!v) return
      lastEsc = -1e5
      cancel()
      input.value = ''
      queue = /^(?:fill|ghost|path) /i.test(v) ? [v] : v.split(/\s+then\s+/i)
      if (queue.length > 8) {
        queue = []
        return say('Use up to eight steps at once.')
      }
      guard(() => step(queue.shift()))
    }
    function dictate() {
      if (paused) return
      if (voice) {
        voice.stop()
        return
      }
      const Speech = window.SpeechRecognition || window.webkitSpeechRecognition
      if (!Speech) return say('Speech recognition is unavailable. Use your keyboard microphone.')
      const rec = (voice = new Speech())
      const run = token
      rec.lang = hooks.lang?.() || navigator.language || 'en-US'
      rec.interimResults = true
      rec.onresult = (e) => {
        if (run !== token || !live) return
        input.value = Array.from(e.results, (s) => s[0].transcript)
          .join(' ')
          .trim()
        if (e.results[e.results.length - 1].isFinal) send()
      }
      rec.onend = () => {
        if (voice === rec) voice = null
        $('.mic').classList.remove('hot')
      }
      rec.onerror = (e) => {
        if (run === token) say('Microphone · ' + e.error)
      }
      rec.start()
      $('.mic').classList.add('hot')
      say('Listening… say a command. Speech may be processed online.')
    }
    $('.mic').onclick = () => {
      if (!voice) cancel()
      guard(dictate)
    }
    $('.run').onclick = send
    $('.pause').onclick = pause
    $('.stop').onclick = stop
    $('.mini').onclick = () => {
      $('.mini').textContent = dock.classList.toggle('small') ? '+' : '−'
    }
    $('.targets').onclick = targetList
    $('.help').onclick = help
    $('.undo').onclick = () => {
      cancel()
      guard(() => step('undo'))
    }
    $('.log').onclick = () => {
      cancel()
      say('This tab · actions in this session')
      panel.hidden = false
      const p = document.createElement('p')
      p.textContent = history.join('\n') || 'No actions yet.'
      panel.append(p)
    }
    $('.guide').hidden = !hooks.guide
    $('.guide').onclick = () => {
      cancel()
      input.placeholder = 'Where can I start a new task?'
      input.focus()
      say('Describe what you want to do. I can suggest a visible control.')
    }
    $('.no').onclick = () => {
      cancel()
      say('Cancelled. Ready for another instruction.')
    }
    $('.yes').onclick = (e) => {
      if (!e.isTrusted || paused || !confirmAction) return
      const fn = confirmAction
      hide()
      guard(fn)
    }
    input.onkeydown = (e) => {
      if (e.key === 'Enter' && !e.isComposing) {
        e.preventDefault()
        send()
      }
    }
    input.oninput = () => {
      if (confirmAction || queue.length) {
        cancel()
        say('Previous action cleared.')
      }
    }
    listen(
      window,
      'keydown',
      (e) => {
        if (e.key !== 'Escape' || e.repeat) return
        const t = performance.now()
        if (t - lastEsc < 700) stop()
        else {
          cancel()
          say('Current step cancelled. Press Esc again to close.')
          lastEsc = t
        }
      },
      true,
    )
    listen(window, 'pagehide', stop)
    listen(
      document,
      'pointerdown',
      (e) => {
        if (confirmAction && !e.composedPath().includes(host)) {
          cancel()
          say('Page interaction cleared the pending action.')
        }
      },
      true,
    )
    listen(document, 'visibilitychange', () => {
      if (document.hidden) {
        cancel()
        say('Tab hidden. Pending commands cleared.')
      }
    })
    listen(window, 'blur', () => {
      if (confirmAction || queue.length || voice) {
        cancel()
        say('Window lost focus. Review the action again.')
      }
    })
    const head = $('.hd')
    head.onpointerdown = (e) => {
      if (e.target.closest('button')) return
      let b = dock.getBoundingClientRect()
      drag = [e.clientX - b.x, e.clientY - b.y]
      head.setPointerCapture(e.pointerId)
    }
    head.onpointermove = (e) => {
      if (!drag) return
      const x = Math.max(4, Math.min(innerWidth - dock.offsetWidth - 4, e.clientX - drag[0]))
      const y = Math.max(4, Math.min(innerHeight - dock.offsetHeight - 4, e.clientY - drag[1]))
      Object.assign(dock.style, { left: x + 'px', top: y + 'px', right: 'auto', bottom: 'auto' })
    }
    head.onlostpointercapture = () => (drag = null)
    const resize = new ResizeObserver(() => {
      const b = dock.getBoundingClientRect()
      if (b.bottom > innerHeight || b.right > innerWidth)
        Object.assign(dock.style, { left: 'auto', top: 'auto', right: '14px', bottom: '14px' })
    })
    resize.observe(dock)
    controller.signal.addEventListener('abort', () => resize.disconnect())
    session = {
      stop,
      remote(cmd, reply) {
        if (
          paused ||
          confirmAction ||
          remoteDone ||
          queue.length ||
          !live ||
          document.hidden ||
          !cmd ||
          cmd.length > 1800 ||
          !/^(?:click|tap|open|press|show|highlight|type|scroll|find|wait|export table|next heading)\b/i.test(
            cmd,
          )
        )
          return reply(false)
        lastEsc = -1e5
        cancel()
        remoteDone = reply
        dock.classList.remove('small')
        ask('Cross-tab step on ' + location.hostname + '\n' + cmd, () => step(cmd), 'Review step')
      },
      fill(value) {
        if (paused) pause()
        cancel()
        dock.classList.remove('small')
        $('.mini').textContent = '−'
        input.value = String(value || '')
        input.focus()
        say('Press Enter to try this command.')
      },
    }
    say('Try “Show ' + (hooks.run ? 'Files' : 'Search') + '” or choose Targets. Esc twice to exit.')
    status()
    input.focus()
  }
  globalThis.VenomDive = Object.freeze({
    toggle,
    remote: (cmd, reply) => (session ? session.remote(cmd, reply) : reply(false)),
    fill: (value) => session?.fill(value),
    close: () => session?.stop(),
    active: () => !!session,
  })
})()
