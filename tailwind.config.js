/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './templates/**/*.html',
    './apps/**/*.html',
    './apps/**/templates/**/*.html',
    './apps/**/*.py',
    './static/**/*.js',
    './apps/**/static/**/*.js',
  ],
  theme: {
    extend: {
      colors: {
        onyx: '#0B0F19',
        rose: {
          50: '#FFF1F2',
          100: '#FFE4E6',
          200: '#FECDD3',
          300: '#FDA4AF',
          400: '#FB7185',
          500: '#F43F5E',
          600: '#E11D48',
          700: '#BE123C',
          800: '#9F1239',
          900: '#881337',
          950: '#4C0519',
        },
      },
    },
  },
  plugins: [],
}
