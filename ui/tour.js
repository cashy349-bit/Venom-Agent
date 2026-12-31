'use strict'
;(() => {
  if (!launchOptions.has('tour')) return
  const start = async () => {
    if (!st || !$('#prompt')) {
      if (document.querySelector('#boot') || document.querySelector('.connect')) setTimeout(start, 90)
      return
    }
    if (!st.temporary) return
    const settings = await api('studio', { op: 'overview' })
    const port = Number(settings.prefs.companion)
    if (!port) return
    const address = 'http://127.0.0.1:' + port
    const sample = '/calc 12*7',
      design = '/designkit #71f4c1',
      dive = 'Type Launch plan into Title then Click Save note'
    const lessons = [
      [
        'Mission control',
        'Run a calculation',
        'Type the command below or tap Fill command. Press the green arrow in the message box to run it.',
        sample,
        'The local calculator should return 84. Leave Local tools selected.',
      ],
      [
        'Activity',
        'Replay a mission',
        'Open Replay at the top of the completed mission. Move the slider to inspect each recorded event.',
        '',
        'Replay only shows the history. It never runs the command again.',
      ],
      [
        'Local tools',
        'Make a design kit',
        'Use the green arrow again. This command builds a color palette, a stylesheet and an HTML preview.',
        design,
        'The green hex value controls the accent. The command runs on your device.',
      ],
      [
        'Project files',
        'Find the output',
        'Look for design-kit.html, design-tokens.css and tokens.json under Runs. Tap a file to inspect its contents.',
        '',
        'The next step opens your generated HTML in a phone frame.',
      ],
      [
        'Mobile preview',
        'Try a tablet width',
        'Open the Viewport list in Preview. Pick 768 × 1024 · Tablet. Scroll down to try an edit in Live source.',
        '',
        'The frame runs inline CSS. Script execution is off. Local edits here are temporary.',
      ],
      [
        'Venom OS',
        'Explore your agents',
        'Tap Agents in the bottom dock. Drag across an empty part of the sphere to rotate it. Tap a role to see its missions.',
        '',
        'The desktop shows recent work. A dash in a resource ring means no sensor reading is available.',
      ],
      [
        'Studio · Master',
        'Check before writing',
        'Tap Dry run. Review the steps, close the dialog and choose Run mission. When the file request appears, read it.',
        '',
        'The sample multiplies 42 by 7, runs three more cases and asks to write Reports/review.txt.',
      ],
      [
        'Approval',
        'Review the file',
        'Check the filename and contents. If they match the example, tap Approve once. You can cancel or skip this exercise.',
        'Reports/review.txt',
        'The total should be 294. Only you can approve the write.',
      ],
      [
        'VenomDive',
        'Save a practice note',
        'Tap Load steps. Press Enter or the send arrow in the controller. Review Replace text, then Click once to save the note.',
        dive,
        'The controller acts on the practice page. You can press Esc to cancel.',
      ],
      [
        'Studio · Devices',
        'Pair a companion',
        'Keep monitor and submit checked. Tap Create key. Tap Copy and close the dialog. Keep the device key private.',
        '',
        'For the Android app, tap Pair device. Enter the address below and the key, then tap Save and connect.',
      ],
      [
        'Companion',
        'Send a second mission',
        'Tap Open companion. In the new tab, paste the device key and tap Connect. Run this command and open the completed row. Return here afterward.',
        '/calc 9*9',
        'On the same device, expect 81. Tap Refresh if the new row has not appeared yet.',
      ],
      [
        'Model setup',
        'Connect AI chat',
        'These exercises used local tools. For optional AI chat, end practice with Ctrl+C in Termux. From the Venom-Agent-Full folder, run the command below.',
        'python start.py --chat',
        'Enter your OpenRouter model ID and key at the private terminal prompts. Open the new link, select the model and use Chat mode. Provider charges may apply.',
      ],
      [
        'Finish',
        'Start your own project',
        'End practice with Ctrl+C. In the Venom-Agent-Full folder run the command below, then open the new private link.',
        'python run.py --no-browser',
        'Regular mode uses your saved workspace. To pair there, enable COMPANION_PORT=8791 and create a new key. Run python start.py to practice again.',
      ],
    ]
    const rail = document.createElement('aside')
    rail.id = 'vCoach'
    rail.setAttribute('aria-label', 'Live tour')
    document.body.prepend(rail)
    document.body.classList.add('vTraining')
    let ix = 0,
      lastId = 0,
      current = -1,
      changed = false,
      marked = null,
      sawDry = false,
      seenRole = false,
      opened = false,
      complete = new Set()
    const esc = E
    const $c = (s) => rail.querySelector(s)
    const pad = (n) => String(n).padStart(2, '0')
    const baseId = () => Math.max(0, ...st.jobs.map((j) => Number(j.id)))
    const file = (name) => st.files.find((x) => x.name.endsWith('/' + name) || x.name === name)
    const done = (cmd) => st.jobs.find((j) => j.status === 'done' && j.prompt.trim() === cmd)
    const focusNode = (selector, reveal = true) => {
      const node = typeof selector === 'string' ? $(selector) : selector
      if (node === marked) return
      marked?.classList.remove('v-target')
      marked = node
      if (!node) return
      node.classList.add('v-target')
      const bounds = node.getBoundingClientRect()
      if (
        reveal &&
        (bounds.top < $('#main').getBoundingClientRect().top + 4 || bounds.bottom > innerHeight - 6)
      )
        node.scrollIntoView({ block: 'center', behavior: 'instant' })
    }
    const status = (txt, ok = false) => {
      if (!$c('#vState')) return
      if ($c('#vState').textContent !== txt) $c('#vState').textContent = txt
      $c('#vState').classList.toggle('good', ok)
      if (ok) {
        complete.add(ix)
        $c('#vCount').textContent = complete.size + (complete.size === 1 ? ' check passed' : ' checks passed')
      }
    }
    const controls = () => {
      const actions = {
        0: ['Fill command', 'Keyboard'],
        1: ['Open replay', 'Play'],
        2: ['Fill command', 'Keyboard'],
        3: ['Open Files', 'Files'],
        4: ['Open Preview', 'Smartphone'],
        5: ['Show agents', 'Bot'],
        6: ['Show Dry run', 'Eye'],
        7: ['Find request', 'Search'],
        8: ['Load steps', 'Crosshair'],
        9: ['Show Create key', 'KeyRound'],
        10: ['Open companion', 'ArrowUpRight'],
        11: ['View models', 'Cpu'],
        12: ['Restart tour', 'RotateCcw'],
      }
      return actions[ix]
    }
    const title = () => {
      const [k, t, s, code, tip] = lessons[ix]
      const [label, ic] = controls()
      rail.innerHTML = `<div class="vt-top"><img alt="" src="/venom.svg" width="29"><strong>Live tour</strong><span>1.3</span><button type="button" id="vHide" title="Hide or show guide" aria-label="Hide or show guide">${I('Minus')}</button></div>
   <div class="vt-intro"><label class="vt-picker"><span>${pad(ix + 1)} / ${lessons.length}</span><b>${esc(k)}</b>${I('ChevronDown')}<select id="vCh" aria-label="Go to lesson">${lessons.map(([a, b], i) => `<option value="${i}" ${ix === i ? 'selected' : ''}>${pad(i + 1)} · ${esc(b)}</option>`).join('')}</select></label>
   <div class="vt-progress">${lessons.map((_, i) => `<i class="${i <= ix ? 'open' : ''}"></i>`).join('')}</div></div>
   <div class="vt-text"><h2>${esc(t)}</h2><p id="vHint">${esc(s)}</p>
   ${code ? `<div class="vt-code">${esc(code)}</div>` : ''}
   ${[9, 10].includes(ix) ? `<div class="vt-code">${esc(address)}</div>` : ''}
   <div class="vt-tip">${esc(tip)}</div>
   <div id="vState" role="status"></div></div>
   <div class="vt-bottom"><div class="vt-controls"><button id="vTry">${I(ic)}<span>${esc(label)}</span></button>
   <button id="vPrev" aria-label="Previous lesson" title="Previous lesson" ${ix === 0 ? 'disabled' : ''}>${I('ArrowLeft')}</button>
   <button id="vNext">${ix === lessons.length - 1 ? 'Finish' : 'Next'}${I('ArrowRight')}</button></div>
   <div class="vt-meta">Practice only<span id="vCount">${complete.size} ${complete.size === 1 ? 'check' : 'checks'} passed</span></div></div>`
      rail.dataset.step = ix
      $c('#vCh').onchange = (e) => move(Number(e.target.value))
      $c('#vTry').onclick = () => assist().catch((e) => status(e.message))
      $c('#vNext').onclick = () => (ix === lessons.length - 1 ? fold() : move(ix + 1))
      $c('#vPrev').onclick = () => move(ix - 1)
      $c('#vHide').onclick = fold
      rail.scrollTop = 0
    }
    function fold() {
      const collapsed = document.body.classList.toggle('vFolded')
      $c('#vHide').innerHTML = I(collapsed ? 'Plus' : 'Minus')
      if (collapsed) focusNode(null)
      else tick()
    }
    const waitFor = async (selector, id = ix) => {
      for (let n = 0; n < 65; n++) {
        if (ix !== id) return
        if ($(selector)) return $(selector)
        await new Promise((r) => setTimeout(r, 90))
      }
      throw Error('This panel took too long. Use the lesson selector to reopen it.')
    }
    async function loadPreview() {
      if (!file('design-kit.html')) {
        status('Make a design kit in step 03 first.')
        return
      }
      await OS13.action('Open', 'preview')
      const select = await waitFor('#src13')
      if (!select) return
      select.value = file('design-kit.html').id
      select.dispatchEvent(new Event('change'))
      focusNode('#device13')
    }
    async function move(n) {
      if (n < 0 || n >= lessons.length) return
      const prev = ix
      ix = n
      current = n
      lastId = baseId()
      changed = false
      opened = false
      focusNode(null)
      close()
      if (VenomDive.active()) VenomDive.close()
      title()
      try {
        if (n === 0 || n === 2) {
          model = 'local'
          agent = 'Atlas'
          goHome('', true)
          focusNode('#prompt')
        }
        if (n === 1) {
          const job = done(sample)
          if (job && detail?.id !== job.id) await openJob(job.id)
          if (!job) {
            show('runs')
            status('Run step 01 to see the replay.')
          } else focusNode('[data-act=os13Replay]')
        }
        if (n === 3) {
          show('files')
          const f = file('design-kit.html')
          if (f) focusNode('[data-act=view][data-v="' + f.id + '"]')
          else status('Run step 03 to generate the files.')
        }
        if (n === 4) {
          show('os')
          await loadPreview()
        }
        if (n === 5) {
          seenRole = false
          show('os')
          focusNode('#dock-fleet', false)
        }
        if (n === 6 || n === 9) {
          sawDry = false
          await hubAction('Tab', n === 6 ? 'Master' : 'Devices')
          const selector = n === 6 ? '[data-act=hubDry]' : '[data-act=hubIssue]'
          const node = await waitFor(selector, n)
          if (node && ix === n) focusNode(node)
        }
        if (n === 7) {
          const q = st.jobs.find((j) => j.mode === 'Master' && j.status === 'waiting')
          if (q && q.id !== detail?.id) await openJob(q.id)
          else if (!q && file('Reports/review.txt')) show('files')
          else if (!q && prev !== 6) {
            show('runs')
            status('Run the sample in step 07 first.')
          }
        }
        if (n === 8) {
          show('dive')
          focusNode('.diveIntro [data-act=diveToggle]')
        }
        if (n === 10) {
          show('os')
          await OS13.action('Open', 'devices')
          status('Connect with the device key from step 10.')
        }
        if (n === 11) {
          await action('models')
          status('Optional · use your own provider account.')
        }
        if (n === 12) {
          show('os')
          status('Practice files disappear when you stop this server.')
        }
      } catch (e) {
        status(e.message)
      }
      if (ix === n) tick()
    }
    async function assist() {
      close()
      if (ix === 0 || ix === 2) {
        model = 'local'
        lastId = baseId()
        if (!$('#prompt')) goHome('', true)
        let field = $('#prompt'),
          cmd = ix === 0 ? sample : design
        if (field.value && field.value !== cmd && !confirm('Replace this practice draft?')) return
        field.value = cmd
        field.dispatchEvent(new Event('input', { bubbles: true }))
        focusNode('[data-act=submit]')
        return
      }
      if (ix === 1) {
        const job = done(sample)
        if (!job) return move(0)
        return OS13.action('Replay', job.id)
      }
      if (ix === 3) {
        show('files')
        return
      }
      if (ix === 4) {
        if (!file('design-kit.html')) return move(2)
        return loadPreview()
      }
      if (ix === 5) return OS13.action('Open', 'fleet')
      if (ix === 6 || ix === 9) {
        const el = $(ix === 6 ? '[data-act=hubDry]' : '[data-act=hubIssue]')
        if (!el) return move(ix)
        el.scrollIntoView({ block: 'center', behavior: 'instant' })
        focusNode(el)
      }
      if (ix === 7) {
        const job = st.jobs.find((j) => j.mode === 'Master' && j.status === 'waiting')
        if (job) return openJob(job.id)
        if (file('Reports/review.txt')) return action('view', String(file('Reports/review.txt').id))
        return move(6)
      }
      if (ix === 8) {
        if (!$('#diveTitle')) show('dive')
        if (!VenomDive.active()) toggleDive()
        VenomDive.fill(dive)
        focusNode(null)
        status('Press Enter or ↑. Confirm each action.')
        return
      }
      if (ix === 10) {
        window.open(address + '/?tour', '_blank', 'noopener,noreferrer')
        opened = true
        return
      }
      if (ix === 11) return action('models')
      if (ix === 12) {
        complete.clear()
        return move(0)
      }
    }
    function tick() {
      if (!st || current !== ix || document.body.classList.contains('vFolded')) return
      if (ix === 0 || ix === 2) {
        const cmd = ix === 0 ? sample : design
        if ($('#prompt')) {
          const ok = $('#prompt').value.trim() === cmd
          focusNode(ok ? '[data-act=submit]' : '#prompt', false)
          status(ok ? 'Ready. Tap the up arrow to start.' : 'Waiting for your command')
        }
        if (detail?.id > lastId && detail.prompt.trim() === cmd) {
          if (detail.status === 'done') {
            const ok = ix === 0 ? detail.answer.includes('84') : !!file('design-kit.html')
            if (ok) {
              status(ix === 0 ? '84 · Calculation verified' : 'Design kit created', true)
              focusNode('.result')
            } else status('Checking the result…')
          } else if (detail.status === 'failed') status('Open the error or refill and retry.')
          else status('Running your mission…')
        } else if (detail?.id > lastId) status('Try the exact sample or move to the next lesson.')
      }
      if (ix === 1 && $('#screen13')) {
        status('Replay opened · no actions repeated', true)
        focusNode('#seek13', false)
      }
      if (ix === 3 && file('design-kit.html') && file('tokens.json') && file('design-tokens.css'))
        status('All three outputs found', true)
      if (ix === 4 && $('#device13')) {
        const ok = $('#device13').value.startsWith('768')
        status(ok ? 'Tablet viewport selected' : 'Try the 768 px preset', ok)
        if (ok) focusNode(null)
      }
      if (ix === 5 && $('#space13')) {
        if (!seenRole) {
          focusNode('#space13', false)
          seenRole = true
        }
        status('3D agent view opened', true)
      }
      if (ix === 6) {
        if (modal.open && modal.textContent.includes('Dry run')) sawDry = true
        if (sawDry && !modal.open && $('[data-act=hubExecute]')) {
          status('Dry run reviewed. Choose Run mission.')
          focusNode('[data-act=hubExecute]')
        }
        if (detail?.mode === 'Master' && detail.id > lastId && detail.status === 'waiting') {
          complete.add(6)
          move(7)
          return
        }
      }
      if (ix === 7) {
        if (detail?.mode === 'Master' && detail.status === 'waiting') {
          focusNode('.alert')
          status('Waiting for your review')
        } else if (file('Reports/review.txt')) {
          status('Reports/review.txt saved', true)
          $c('#vTry span').textContent = 'Read report'
          focusNode('.result')
        }
      }
      if (ix === 8 && file('Dive notes/Launch plan.md')) {
        status('Practice note saved to Files', true)
        focusNode('#diveSaved', false)
      }
      if (ix === 9 && modal.open && $('#secret12')) {
        status('Device key created. Copy it before closing.', true)
        changed = true
      }
      if (ix === 9 && changed && !modal.open) status('Ready to pair. Go to the next lesson.', true)
      if (ix === 10) {
        const j = st.jobs.find((j) => j.prompt.trim() === '/calc 9*9' && j.status === 'done' && j.id > lastId)
        if (j) status('Mission #' + j.id + ' completed. Check for 81.', true)
        else if (opened) status('Keep this tab open. Return after reading the result.')
      }
    }
    await move(0)
    setInterval(tick, 300)
  }
  start().catch(error)
})()
