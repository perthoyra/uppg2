import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Forward /api/* to pyapi (func start) so the browser sees one origin (no CORS needed).
    // pyapi's routes already start with /api, so the path is passed on unchanged.
    // 127.0.0.1, not localhost: func start only listens on IPv4, and Node may
    // resolve localhost to the IPv6 address ::1.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:9000',
        changeOrigin: true,
      },
    },
  },
})
