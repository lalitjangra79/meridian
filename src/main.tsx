import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { App } from './App'
import { registerMotion } from './lib/motion'
import './styles.css'

// Register plugins before the first render: a table's layout effect can ask
// Flip for a snapshot before any provider effect has run.
registerMotion()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
