import './tokens.css'
import { createApp } from 'vue'
import App from './App.vue'
import './style.css'
import './scenes.css'
import './media.css'
import './home.css'
import './band-skins.css'
import './p17.css'

const THEME_COLORS = { light: '#f8f8f5', sepia: '#f4efe6', dark: '#12151c' }
try {
  const saved = localStorage.getItem('gba-theme')
  const theme = saved === 'light' || saved === 'sepia' || saved === 'dark'
    ? saved
    : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
  document.documentElement.dataset.theme = theme
  const scheme = document.querySelector('meta[name="color-scheme"]')
  if (scheme) scheme.content = theme === 'dark' ? 'dark' : 'light'
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.content = THEME_COLORS[theme]
} catch {
  document.documentElement.dataset.theme = document.documentElement.dataset.theme || 'light'
}

createApp(App).mount('#app')
