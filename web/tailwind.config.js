/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        slop: {
          clean: "#10b981",
          light: "#f59e0b",
          heavy: "#f97316",
          pure: "#ef4444",
        },
      },
    },
  },
  plugins: [],
};
