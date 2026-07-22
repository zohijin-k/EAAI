import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#0B1F3A",
          900: "#0F2A4A",
          800: "#123C73",
          700: "#1a5499",
        },
        accent: {
          50: "#eefdf6",
          100: "#d0f9e6",
          200: "#a3f3cd",
          300: "#6EEAB0",
          400: "#3DDC97",
          500: "#2bc97f",
          600: "#1da668",
        },
        mint: {
          50: "#eefdf6",
          100: "#d0f9e6",
          200: "#a3f3cd",
          300: "#6EEAB0",
          400: "#3DDC97",
          500: "#2bc97f",
          600: "#1da668",
        },
      },
      boxShadow: {
        panel: "0 20px 60px rgba(11, 31, 58, 0.12)",
        "glow-accent": "0 0 0 1px rgba(61,220,151,0.35), 0 0 40px rgba(61,220,151,0.2)",
        "glow-lg": "0 0 80px rgba(61,220,151,0.35)",
        card: "0 4px 24px rgba(11,31,58,0.07)",
        "card-hover": "0 16px 56px rgba(11,31,58,0.18)",
        hero: "0 32px 80px rgba(8,27,51,0.5)",
        gold: "0 8px 32px rgba(245,158,11,0.3)",
        silver: "0 8px 32px rgba(148,163,184,0.25)",
        bronze: "0 8px 32px rgba(180,83,9,0.25)",
      },
      backgroundImage: {
        "hero-gradient": "linear-gradient(140deg, #081B33 0%, #0d2a50 50%, #123C73 100%)",
        "card-gradient": "linear-gradient(145deg, #ffffff 0%, #f8fafc 100%)",
        grid: "linear-gradient(rgba(255,255,255,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.05) 1px, transparent 1px)",
        "grid-light": "linear-gradient(rgba(15,42,74,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(15,42,74,0.05) 1px, transparent 1px)",
        "accent-gradient": "linear-gradient(135deg, #3DDC97 0%, #2bc97f 100%)",
        "navy-gradient": "linear-gradient(135deg, #0B1F3A 0%, #123C73 100%)",
      },
      animation: {
        float: "float 4s ease-in-out infinite",
        "float-2": "float 4s ease-in-out 1.4s infinite",
        "float-3": "float 4s ease-in-out 2.8s infinite",
        "glow-pulse": "glowPulse 2.5s ease-in-out infinite",
        "fade-in": "fadeIn 0.6s ease-out forwards",
        "slide-up": "slideUp 0.7s ease-out forwards",
        "slide-up-2": "slideUp 0.7s ease-out 0.15s forwards",
        "slide-up-3": "slideUp 0.7s ease-out 0.3s forwards",
        "ping-slow": "ping 2.5s cubic-bezier(0, 0, 0.2, 1) infinite",
        "flow-dash": "flowDash 1.2s linear infinite",
        shimmer: "shimmer 2.5s linear infinite",
        "spin-slow": "spin 4s linear infinite",
        "step-glow": "stepGlow 1.8s ease-in-out infinite",
      },
      keyframes: {
        float: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-10px)" },
        },
        glowPulse: {
          "0%, 100%": { boxShadow: "0 0 20px rgba(61,220,151,0.2)" },
          "50%": { boxShadow: "0 0 60px rgba(61,220,151,0.5)" },
        },
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(24px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        flowDash: {
          "0%": { strokeDashoffset: "20" },
          "100%": { strokeDashoffset: "0" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% center" },
          "100%": { backgroundPosition: "200% center" },
        },
        stepGlow: {
          "0%, 100%": {
            boxShadow: "0 0 0 0 rgba(61,220,151,0.4)",
            transform: "scale(1)",
          },
          "50%": {
            boxShadow: "0 0 0 8px rgba(61,220,151,0)",
            transform: "scale(1.05)",
          },
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
