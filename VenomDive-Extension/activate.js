globalThis.VenomDive.toggle({ tabs: () => chrome.runtime.sendMessage({ operation: 'tabs' }) })

if (!globalThis.venomListener13 && chrome.runtime?.onMessage) {
  globalThis.venomListener13 = true
  chrome.runtime.onMessage.addListener((msg, from, reply) => {
    if (
      from.id !== chrome.runtime.id ||
      from.url !== chrome.runtime.getURL('tabs.html') ||
      msg.op !== 'venomStep'
    )
      return
    if (msg.address !== location.href) {
      reply(false)
      return
    }
    VenomDive.remote(msg.cmd, reply)
    return true
  })
}
