import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import './styles.css'
import './workspace.css'
const root = createRoot(document.getElementById('root')!)
async function boot() {
  const response = await fetch('/health', { cache: 'no-store' })
  if (!response.ok) throw Error()
  const config = await response.json()
  if (config.records) {
    const { Records } = await import('./Records')
    root.render(<Records />)
  } else if (typeof config.demo === 'boolean') {
    const { PublicDemo, App } = await import('./Legacy')
    root.render(config.demo ? <PublicDemo /> : <App />)
  } else throw Error()
}
boot().catch(() =>
  root.render(<main role="alert">ClaimDesk is unavailable. Check the local server and reload.</main>),
)
