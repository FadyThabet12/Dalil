/** Colours come from CSS variables (src/index.css) so light/dark are defined in exactly one place. */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["IBM Plex Sans Arabic", "Noto Sans Arabic", "Segoe UI", "Tahoma", "system-ui", "sans-serif"],
        brand: ["Cairo", "IBM Plex Sans Arabic", "Segoe UI", "Tahoma", "sans-serif"],
      },
      colors: {
        ink: "var(--ink)", muted: "var(--muted)", line: "var(--line)", surface: "var(--surface)",
        brand: "var(--blue)", teal: "var(--teal)", gold: "var(--gold)",
      },
    },
  },
  plugins: [],
};
