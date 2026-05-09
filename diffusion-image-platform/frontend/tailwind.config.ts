import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: {
          900: "#0b0b0f",
          800: "#14141b",
          700: "#1f1f2a",
          600: "#2a2a38",
        },
        accent: {
          400: "#7c7cff",
          500: "#5b5bff",
          600: "#4040e0",
        },
      },
    },
  },
  plugins: [],
};

export default config;
