import { useCallback, useEffect, useState } from 'react'

const KEY = 'sentira-theme'

function current() {
  return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'
}

/**
 * Light/dark theme, persisted to localStorage and applied to <html data-theme>.
 * The initial value is set by the inline script in index.html to avoid a flash.
 */
export function useTheme() {
  const [theme, setTheme] = useState(current)

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    try { localStorage.setItem(KEY, theme) } catch { /* ignore */ }
  }, [theme])

  const toggle = useCallback(() => setTheme((t) => (t === 'dark' ? 'light' : 'dark')), [])
  return { theme, toggle }
}
