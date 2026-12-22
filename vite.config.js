import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // /api 요청은 FastAPI 백엔드(backend/)로 넘긴다. preview에도 같이 적용된다.
  server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})
