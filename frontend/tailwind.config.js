/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f4ff',
          100: '#e0e9ff',
          500: '#4f7df5',
          600: '#3b66e8',
          700: '#2d53d0',
          900: '#1a2f7a',
        },
        surface: {
          0: '#0f1117',
          1: '#161b27',
          2: '#1c2333',
          3: '#232b3e',
        },
      },
    },
  },
  plugins: [],
}

