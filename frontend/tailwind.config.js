/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#050505",
        obsidianSecondary: "#101010",
        obsidianCard: "#151515",
        gold: "#D6A94F",
        champagne: "#F5D68B",
        darkGold: "#9C7028",
        positive: "#20C997",
        negative: "#F05D5E",
        canvas: "#050608",
        surface: "#0d0f14",
        elevated: "#151922",
        borderSubtle: "#1f242f",
        accent: "#D6A94F",
        accentHover: "#F5D68B",
        danger: "#F05D5E",
        warning: "#f59e0b",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
