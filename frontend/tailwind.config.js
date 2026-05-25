/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        matsu: {
          bg: '#F5F0E8',
          card: '#FAF7F2',
          text: '#3D3D3D',
          primary: '#8B9D5E',
          primaryHover: '#7A8B4F',
          border: '#E0D8CC',
        },
      },
      fontFamily: {
        serif: ['"Noto Serif SC"', '"Source Han Serif SC"', 'serif'],
      },
    },
  },
  plugins: [],
}
