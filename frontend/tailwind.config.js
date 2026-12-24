/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        charcoal: '#111116',
        surface: '#191922',
        mintGlow: '#3DFFB0'
      }
    }
  },
  plugins: []
}
