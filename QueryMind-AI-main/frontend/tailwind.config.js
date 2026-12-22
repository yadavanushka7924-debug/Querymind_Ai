/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#061026',
          900: '#0B1F4B',
          800: '#142F6B',
          700: '#1F408C',
          100: '#E8EDF8',
          50: '#F0F4FC',
        },
        accent: {
          DEFAULT: '#1FA463',
          hover: '#188A53',
          light: '#E6F7EF',
        },
        brandpurple: {
          DEFAULT: '#4B2E9E',
          hover: '#3D2483',
          light: '#F3EEFB',
        },
        surface: {
          bg: '#F8FAFC',
          card: '#FFFFFF',
          border: '#E2E8F0',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'Courier New', 'monospace'],
      },
      boxShadow: {
        soft: '0 4px 20px -2px rgba(11, 31, 75, 0.05), 0 2px 6px -1px rgba(11, 31, 75, 0.03)',
        'soft-lg': '0 10px 25px -3px rgba(11, 31, 75, 0.08), 0 4px 10px -2px rgba(11, 31, 75, 0.04)',
      }
    },
  },
  plugins: [],
}
