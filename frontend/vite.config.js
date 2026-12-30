import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The backend only allows port 5173 by default, so fail instead of switching.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
})
