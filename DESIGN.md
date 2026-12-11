# Design — Adaptive Learning System

Visual world for the MVP, built 2026-11-14. Source: `frontend/app/globals.css`, `frontend/tailwind.config.js`, `frontend/app/layout.js`.

## World

**Centro de control de evidencia.** The product is an evidence ledger; the interface reads like the control panel of that ledger, not a SaaS card dashboard. Data is the protagonist: dense, aligned, with states legible at a glance.

Mode: **Operate** (app UI). The visitor completes a task; scanability and precision outrank expression.

## Palette

### Dark (default)

| Token | Value | Use |
|---|---|---|
| `--bg` | `#131519` | App ground (warm slate, not pure black) |
| `--surface` | `#1a1d22` | Panels, rows |
| `--raised` | `#21252c` | Readouts, inputs, hover |
| `--line` | `#2a2f37` | Hairlines, dividers |
| `--line-strong` | `#383e47` | Emphasised borders |
| `--ink` | `#f3f0e8` | Primary text (ivory) |
| `--muted` | `#9ba3ab` | Secondary text |
| `--faint` | `#8a929b` | Labels, meta (AA on bg) |
| `--accent` | `#e6a23c` | Primary actions, active state (amber, no glow) |
| `--accent-ink` | `#1a1206` | Text on accent |
| `--ok` | `#62c08f` | Dominado |
| `--info` | `#6fb6d6` | Transferido |
| `--danger` | `#e06c5c` | Alertas, errores |

### Light (`light` class)

| Token | Value |
|---|---|
| `--bg` | `#f2efe8` |
| `--surface` | `#faf8f3` |
| `--raised` | `#ece8de` |
| `--line` | `#d9d3c5` |
| `--line-strong` | `#b8b0a0` |
| `--ink` | `#1a1c20` |
| `--muted` | `#5b626a` |
| `--faint` | `#5f666d` |
| `--accent` | `#a96f14` |
| `--accent-ink` | `#fdf8ec` |

Scene: aula con pantalla compartida; el panel se lee en oscuro, con alto contraste y numerales tabulares.

## Typography

- **Display / UI:** Archivo (variable grotesque, technical register).
- **Data / numerics:** Chivo Mono, with `font-variant-numeric: tabular-nums` (`.tnum`).
- Tracking: `-0.045em` on display headings (`tracking-tightest`); `-0.02em` on titles.
- Body measure 60–70ch; scale steps are deliberate (12 / 13 / 20 / 32 / 48).

## Component language

- **Hairlines, not cards.** Panels are `1px` borders with `border-radius: 4px`; no diffuse shadows; no large radii.
- **Rows and dividers.** Lists use `divide-y` and `border-b`; data is aligned in columns (12-column grid).
- **Instrument readouts.** Big tabular numerals for state, score, fuel, price.
- **Chips.** Small mono uppercase labels with a status dot for states.
- **Buttons.** Square-ish (2–4px radius), ink-on-accent primary, ghost secondary, no glow.
- **Browser surfaces themed:** text selection (accent), caret (accent), scrollbar (line-strong on bg), focus ring (accent).

## Motion

- One authored moment per surface: the evidence row / readout entrance and the state change.
- Exponential ease-out (`[0.16, 1, 0.3, 1]`), spring only for small taps.
- `prefers-reduced-motion` disables transitions and animation.

## Signature interaction

The **línea de evidencia** is a telemetry log: each event carries time, type and result; the student can inspect it. Hover/focus on a row reveals detail. This is the audit surface the product promises.

## Accessibility

- WCAG 2.2 AA verified with axe (0 violations, dark and light, desktop and mobile).
- Skip link, landmarks, `aria-live` on the tutor, labelled inputs, visible focus.
- Contraste verificado: ink/bg ≈ 15:1, muted/bg ≈ 5:1, faint/bg ≈ 5:1 (dark) y ≈ 5:1 (light).

## Archivo de tokens

`frontend/app/globals.css` es la fuente de verdad de los tokens. No duplicar valores en los componentes.
