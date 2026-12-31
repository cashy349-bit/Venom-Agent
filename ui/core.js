// Point clouds on a displaced sphere, projected each frame. No textures or remote assets.
function animateCore(canvas, accent) {
  const context = canvas.getContext('2d'),
    still = matchMedia('(prefers-reduced-motion: reduce)').matches
  const w = (canvas.width = 1360),
    h = (canvas.height = 400),
    cx = w / 2,
    cy = h / 2
  let seed = 8192
  function rnd() {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
  let stars = Array.from({ length: 385 }, () => [rnd() * w, rnd() * h, rnd() * 1.35 + 0.3, rnd() * 6.28])
  let rings = Array.from({ length: 103 }, (_, i) => {
    let b = (i / 102 - 0.5) * Math.PI
    let n = Math.round(250 * Math.cos(b)) + 5
    return Array.from({ length: n }, (_, j) => [b, (2 * Math.PI * j) / n, rnd()])
  })
  let last = -100,
    over = 0,
    hoverX = 0,
    hoverY = 0
  canvas.onpointermove = (e) => {
    let r = canvas.getBoundingClientRect()
    hoverX = (e.clientX - r.left) / r.width - 0.5
    hoverY = (e.clientY - r.top) / r.height - 0.5
    over = 1
  }
  canvas.onpointerleave = () => {
    hoverX = hoverY = over = 0
  }
  function draw(tm) {
    if (!canvas.isConnected) return
    if (!still) requestAnimationFrame(draw)
    if (
      tm - last <
      (document.body.classList.contains('economy') ? 180 : document.body.offsetWidth < 700 ? 65 : 42)
    )
      return
    last = tm
    let t = tm * 0.00034,
      c = context,
      bright = Math.max(window.audioLevel || 0, window.venomLive ? 0.28 + 0.18 * Math.sin(tm / 270) : 0)
    c.clearRect(0, 0, w, h)
    c.globalCompositeOperation = 'source-over'
    for (let [x, y, r, q] of stars) {
      c.fillStyle = accent
      c.globalAlpha = (0.5 + 0.4 * Math.sin(q + t * 2)) * (1 - Math.abs(x - cx) / cx)
      c.fillRect(x + 8 * Math.cos(t + q), y + 5 * Math.sin(q + t), r, r)
    }
    c.strokeStyle = accent
    c.lineWidth = 0.8
    for (let i = 0; i < 72; i++) {
      const [x, y] = stars[i],
        [u, v] = stars[(i * 11 + 7) % 72]
      if ((x - u) ** 2 + (y - v) ** 2 < 34000) {
        c.beginPath()
        c.globalAlpha = 0.09 + 0.06 * Math.cos(t * 3 + i)
        c.moveTo(x + 8 * Math.cos(t + stars[i][3]), y + 5 * Math.sin(stars[i][3] + t))
        c.lineTo(
          u + 8 * Math.cos(t + stars[(i * 11 + 7) % 72][3]),
          v + 5 * Math.sin(stars[(i * 11 + 7) % 72][3] + t),
        )
        c.stroke()
      }
    }
    c.save()
    c.translate(cx, cy)
    c.strokeStyle = accent
    c.lineWidth = 0.8
    for (let k = 0; k < 3; k++) {
      c.beginPath()
      c.globalAlpha = 0.14 + k * 0.022
      c.ellipse(0, 0, 290 + k * 55, 43 + 18 * k, -0.16 + 0.075 * k, 0, Math.PI * 2)
      c.stroke()
      let theta = t * (0.6 + k * 0.13) + k * 3
      let x = (290 + k * 55) * Math.cos(theta),
        y = (43 + 18 * k) * Math.sin(theta)
      c.save()
      c.rotate(-0.16 + 0.075 * k)
      c.globalAlpha = 0.74
      c.beginPath()
      c.arc(x, y, 2.6, 0, 7)
      c.fill()
      c.restore()
    }
    c.globalAlpha = 1
    let grad = c.createRadialGradient(0, 0, 14, 0, 0, 198)
    grad.addColorStop(0, '#041615')
    grad.addColorStop(0.55, '#041614')
    grad.addColorStop(0.73, accent + '24')
    grad.addColorStop(1, accent + '00')
    c.fillStyle = grad
    c.fillRect(-200, -200, 400, 400)
    c.globalCompositeOperation = 'lighter'
    let roll = -0.36 + 0.14 * Math.sin(t * 0.8) + hoverX * 0.5,
      tilt = 0.28 * Math.cos(0.66 * t) + hoverY * 0.4
    let ca = Math.cos(roll),
      sa = Math.sin(roll),
      ct = Math.cos(tilt),
      st = Math.sin(tilt)
    let bands = [[], [], [], [], [], []]
    for (const ring of rings) {
      let b = ring[0][0],
        cb = Math.cos(b),
        sb = Math.sin(b)
      for (const [_, a0, z0] of ring) {
        let a = a0 + t * 0.35,
          ux = Math.cos(a) * cb,
          uz = Math.sin(a) * cb
        let f = 4.7 * ux + 3 * sb + 2 * uz + t * 2
        let q = Math.sin(f) * Math.sin(3.5 * sb - t) + 0.45 * Math.sin(6 * uz - 3 * ux + t)
        let r = (127 + 15 * q + 2 * z0 + bright * 19) * (1 + over * 0.02)
        let dy = r * (sb + 0.078 * Math.sin(f + 0.7) * cb)
        let yy = dy * ct - r * uz * st,
          zz = (r * uz * ct + dy * st) / r,
          xx = ux * r
        let x = xx * ca - yy * sa,
          y = xx * sa + yy * ca
        let k = Math.min(5, Math.max(0, Math.floor(1.5 + zz * 2 + q * 1.6 + z0 * 1.45)))
        bands[k].push(x, y)
      }
    }
    for (let i = 0; i < 6; i++) {
      let b = bands[i]
      c.globalAlpha = [0.07, 0.13, 0.24, 0.45, 0.69, 0.96][i]
      c.fillStyle = i === 5 ? '#adffe0' : accent
      let r = 0.83 + i * 0.22
      c.beginPath()
      for (let k = 0; k < b.length; k += 2) c.rect(b[k], b[k + 1], r, r)
      c.fill()
    }
    c.restore()
  }
  draw(performance.now())
}
function art(which) {
  let path = ''
  for (let i = 0; i < 17; i++) {
    const f = i / 16
    const d = [
      'M12 ' + (75 - i * 1.7) + 'Q47 ' + (78 - i * 3) + ' 69 ' + (49 - i * 1.6) + 'T132 ' + (5 + i * 3.7),
      'M26 ' +
        (36 + i * 1.98) +
        'L68 ' +
        (16 + i * 1.95) +
        'L109 ' +
        (34 + i * 2) +
        'L68 ' +
        (54 + i * 2) +
        'Z',
      'M5 ' +
        (40 + i * 2) +
        'C39 ' +
        (91 - i * 4.5) +
        ' 51 ' +
        (-20 + i * 5.7) +
        ' 83 ' +
        (37 + i * 1.65) +
        'S121 ' +
        (46 - i * 2) +
        ' 142 ' +
        (4 + i * 3.5),
    ][which]
    path += '<path opacity="' + (0.25 + f * 0.7) + '" d="' + d + '"/>'
  }
  return (
    '<svg viewBox="0 0 138 90" fill="none" stroke="currentColor" stroke-width=".9" class="wire">' +
    path +
    '</svg>'
  )
}
