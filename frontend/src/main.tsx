import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { apiUrl } from './lib/api'
import { clearInvalidSavedGrades } from './lib/grades'

clearInvalidSavedGrades()

// Máy chủ demo miễn phí tự ngủ khi không ai dùng: gọi sớm để kịp thức trước khi người dùng đăng nhập.
if (import.meta.env.PROD) fetch(apiUrl('/api/v1/lessons?grade_level=3')).catch(() => {})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
