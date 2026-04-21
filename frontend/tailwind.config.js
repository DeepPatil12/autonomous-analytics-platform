/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}",
    "./public/index.html"
  ],
  darkMode: 'class', // Enable class-based dark mode
  theme: {
    extend: {
      colors: {
        background: 'var(--background)',
        surface: 'var(--surface)',
        textMain: 'var(--text-main)',
        textMuted: 'var(--text-muted)',
        borderBase: 'var(--border-base)',
        primary: 'var(--primary)',
        primaryHover: 'var(--primary-hover)',
        neumorphLight: 'var(--neumorph-light)',
        neumorphDark: 'var(--neumorph-dark)',
      },
      boxShadow: {
        'neumorph-light': '8px 8px 16px #d1d9e6, -8px -8px 16px #ffffff',
        'neumorph-light-inset': 'inset 8px 8px 16px #d1d9e6, inset -8px -8px 16px #ffffff',
        'neumorph-dark': '8px 8px 16px #0a0a0c, -8px -8px 16px #1c1c20',
        'neumorph-dark-inset': 'inset 8px 8px 16px #0a0a0c, inset -8px -8px 16px #1c1c20',
        'glass': '0 8px 32px 0 rgba(0, 0, 0, 0.37)'
      }
    },
  },
  plugins: [],
}
