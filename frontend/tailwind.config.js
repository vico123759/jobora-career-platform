/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        charcoal: '#111116',
        surface: '#191922',
        purpleGlow: '#8b5cf6'
      }
    }
  },
  plugins: []
}
