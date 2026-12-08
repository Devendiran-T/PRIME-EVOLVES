/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#050505",
        obsidianSecondary: "#0B0B0B",
        obsidianPanel: "#101010",
        obsidianCard: "#151515",
        gold: "#D6A94F",
        champagne: "#F5D68B",
        darkGold: "#9C7028",
        positive: "#20C997",
        negative: "#F05D5E",
        canvas: "#050505",
        surface: "#0B0B0B",
        elevated: "#101010",
        cardSurface: "#151515",
        borderSubtle: "#292929",
        textPrimary: "#FFFFFF",
        textSecondary: "#A0A0A0",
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
