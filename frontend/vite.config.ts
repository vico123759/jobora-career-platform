import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: { chunkSizeWarningLimit: 600 },
  server: { port: 5173 },
  define: {
    'import.meta.env.VITE_API_BASE_URL': JSON.stringify(
      import.meta.env.VITE_API_BASE_URL || 'https://jobora-api.onrender.com/api/v1'
    ),
  },
})
