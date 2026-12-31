chrome.action.onClicked.addListener(async (tab) => {
  try {
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['dive.js', 'activate.js'] })
    await chrome.action.setBadgeText({ tabId: tab.id, text: '' })
  } catch {
    await chrome.action.setBadgeText({ tabId: tab.id, text: '!' })
    await chrome.action.setTitle({ tabId: tab.id, title: 'Open a regular web page and click again.' })
  }
})
chrome.runtime?.onMessage?.addListener((msg, sender, reply) => {
  if (sender.id !== chrome.runtime.id || msg.operation !== 'tabs') return
  chrome.runtime.openOptionsPage().then(
    () => reply(true),
    () => reply(false),
  )
  return true
})
