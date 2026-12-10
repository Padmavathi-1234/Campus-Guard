/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        shout: '#FDE047',
        'on-shout': '#000000',
        void: '#0A0A0A',
        surface: '#171717',
        'surface-raised': '#222222',
        line: '#2E2E2E',
        text: '#FFFFFF',
        'text-muted': '#A3A3A3',
      },
      fontFamily: {
        sans: [
          'system-ui',
          '-apple-system',
          '"Segoe UI"',
          'Roboto',
          '"Helvetica Neue"',
          'Arial',
          'sans-serif',
        ],
      },
    },
  },
  plugins: [],
}
