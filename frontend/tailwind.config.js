/** @type {import('tailwindcss').Config} */
module.exports = {
    darkMode: ["class"],
    content: [
    "./src/**/*.{js,jsx,ts,tsx}",
    "./public/index.html"
  ],
  theme: {
    extend: {
      // Layer scale: tab bar 50 < cookie banner 1000 < open create menu 1101-1103 < full-screen layers (vehicle info, spotlight error card) 2000-2300 <
      // dialogs/drawers/sheets 2600 < popovers 2700 < Report/confirm 3000+. Everything a visitor
      // must reach while the cookie banner shows sits above `banner`.
      zIndex: {
        banner: "1000",
        layer: "2000",
      },
      fontFamily: {
        fredoka: ['Fredoka', 'sans-serif'],
        nunito: ['Nunito', 'sans-serif'],
        // The "data" voice: numbers, stats, kicker labels, status/rarity pill text (Phase 16).
        data: ['Share Tech Mono', 'monospace'],
      },
      // Phase 16 type scale: the only text sizes used in src (see CODE_ATLAS "Design system").
      fontSize: {
        page: ['clamp(1.75rem, 1.45rem + 1.1vw, 2.25rem)', { lineHeight: '1.15' }], // page title, hero stat values (28→36px)
        section: ['1.125rem', { lineHeight: '1.6rem' }], // section heading (Discover style)
        sub: ['1rem', { lineHeight: '1.5rem' }], // sub-heading, dialog/row titles, large body
        title: ['0.9375rem', { lineHeight: '1.35rem' }], // card title
        body: ['0.875rem', { lineHeight: '1.25rem' }], // body text, buttons (md)
        detail: ['0.75rem', { lineHeight: '1rem' }], // details lines, pills, buttons (sm)
        fine: ['0.6875rem', { lineHeight: '1rem' }], // fine print (11px floor, Q-41)
      },
      borderRadius: {
        lg: 'var(--radius)',
        md: 'calc(var(--radius) - 2px)',
        sm: 'calc(var(--radius) - 4px)'
      },
      colors: {
        background: 'hsl(var(--background))',
        warning: { DEFAULT: 'hsl(var(--warning))', foreground: 'hsl(var(--warning-foreground))' },
        success: { DEFAULT: 'hsl(var(--success))', foreground: 'hsl(var(--success-foreground))' },
        foreground: 'hsl(var(--foreground))',
        card: {
          DEFAULT: 'hsl(var(--card))',
          foreground: 'hsl(var(--card-foreground))'
        },
        popover: {
          DEFAULT: 'hsl(var(--popover))',
          foreground: 'hsl(var(--popover-foreground))'
        },
        primary: {
          DEFAULT: 'hsl(var(--primary))',
          foreground: 'hsl(var(--primary-foreground))'
        },
        secondary: {
          DEFAULT: 'hsl(var(--secondary))',
          foreground: 'hsl(var(--secondary-foreground))'
        },
        muted: {
          DEFAULT: 'hsl(var(--muted))',
          foreground: 'hsl(var(--muted-foreground))'
        },
        accent: {
          DEFAULT: 'hsl(var(--accent))',
          foreground: 'hsl(var(--accent-foreground))'
        },
        destructive: {
          DEFAULT: 'hsl(var(--destructive))',
          foreground: 'hsl(var(--destructive-foreground))'
        },
        border: 'hsl(var(--border))',
        input: 'hsl(var(--input))',
        ring: 'hsl(var(--ring))',
        chart: {
          '1': 'hsl(var(--chart-1))',
          '2': 'hsl(var(--chart-2))',
          '3': 'hsl(var(--chart-3))',
          '4': 'hsl(var(--chart-4))',
          '5': 'hsl(var(--chart-5))'
        }
      },
      keyframes: {
        'accordion-down': {
          from: {
            height: '0'
          },
          to: {
            height: 'var(--radix-accordion-content-height)'
          }
        },
        'accordion-up': {
          from: {
            height: 'var(--radix-accordion-content-height)'
          },
          to: {
            height: '0'
          }
        }
      },
      animation: {
        'accordion-down': 'accordion-down 0.2s ease-out',
        'accordion-up': 'accordion-up 0.2s ease-out'
      }
    }
  },
  plugins: [],
};