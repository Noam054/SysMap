---
name: architecture-quiz-ui
description: Design system for SysMap in the Soft Slate (light-leaning) mid-tone aesthetic — tokens, block and button geometry, the app shell, the system-fact form, the Details panel AND the SVG architecture diagram (diagram.js). Offline fonts only; no quiz features.
---

# SysMap UI — Soft Slate (Light-Leaning)

Use this skill when building, styling, or refactoring anything visual in SysMap: the shell and sidebar, the system-fact
intake form, the Details (inspector) panel, and the SVG architecture diagram drawn by `frontend/js/diagram.js`.
Avoid generic SaaS/AI templates. `CLAUDE.md` still applies in full (air-gapped, no CDNs, no new dependencies, keep the
mirrored files in step).

## 1. Aesthetic & Brightness
- **Soft Slate mid-tone, leaning light:** a calm, structured engineering UI between pure white and dark mode. No harsh
  white glare (no `#FFFFFF` page or panel backgrounds) and no heavy dark surfaces.
- Depth comes from layered slate surfaces and `1px` borders, not from shadows or gradients.
- `color-scheme: light`.
- **Forbidden:** purple/pink AI gradients, glassmorphism, glows, heavy drop shadows, bubbly or pill-shaped cards.

## 2. Color Tokens
Define these once as CSS custom properties on `:root`, and use only the tokens in `style.css`. No literal colors
outside `:root`.

| Token | Value | Use |
|---|---|---|
| App background | `#E2E8F0` | page, diagram canvas |
| Block | `#F1F5F9` + `1px solid #CBD5E1` | panels, cards, form containers, the Details panel, dialogs |
| Inset block | `#E8EEF5` | secondary blocks: rows inside a panel, table headers, read-only areas |
| Hover / active surface | `#DCE4EE` | hovered rows, list items, ghost buttons |
| Primary text | `#0F172A` | headings, labels, values |
| Secondary text | `#334155` | hints, metadata, table headers, captions |
| Accent | `#0369A1` (deep technical blue) | primary buttons, focus rings, links, active items, selected options |

- **One accent: `#0369A1`.** `#0F766E` (teal) is the allowed alternative, but it falls just below 4.5:1 on the app
  background and the hover surface, so blue is the choice. Never mix the two.
- **Text contrast:** at least 4.5:1 on every surface it sits on. Do not use lighter greys than `#334155` for text.
- **Status colors:** errors, success and warnings are soft tints of their color with a `1px` border in that color and
  dark text in the same hue (e.g. red text `#B91C1C` on a pale red tint). Never solid bright blocks.
- **Input fields:** `#F8FAFC` fill (one step lighter than the block, so fields read as fields) with a `1px #CBD5E1`
  border, darkening to `#94A3B8` on hover.

## 3. Block & Button Geometry
- **Blocks / panels / cards:** `6px` border radius, `1px` structural border, clear internal padding (`12px–20px`), and
  flat depth only: `box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06)`. Nested blocks use the inset color, not a shadow.
- **Buttons:** uniform height `36px–40px` (a compact `28px–32px` variant only inside dense rows such as list rows),
  `6px` border radius, `12px–16px` horizontal padding, medium weight text.
  - **Primary:** filled accent `#0369A1`, white text.
  - **Secondary:** outlined or tinted slate: `#E8EEF5` fill, `1px #CBD5E1` border, primary text.
  - **Ghost / icon:** transparent, secondary text, hover on `#DCE4EE`. Icon buttons are square at the same height.
  - **Danger:** outlined red; filled red only for the final confirmation in a dialog.
  - **States:** hover visibly darker or tinted; active pressed one step further; `focus-visible` a `2px` accent
    outline with `2px` offset; disabled at reduced opacity with `cursor: not-allowed`.
- **Inputs, selects and the multi-choice box** match the button height (`36px`) and the `6px` radius.

## 4. SVG Diagram Recoloring Permitted
The diagram's colors are written into the SVG (the `C` table, `ROLE_COLORS` and inline colors in `diagram.js`).
Recolor them to this system, even though this changes exported/downloaded SVG and PNG files:

- **Canvas and export background:** `#E2E8F0`, the same in the app and in downloaded files. Keep the CSS dot grid on
  the page canvas in a slightly darker slate (e.g. `#CBD5E1`).
- **Sites:** a dashed `1px` slate frame (`#94A3B8`) on `#E8EEF5`; the site name in primary text, the "SITE" caption in
  secondary text.
- **Segments:** `#F1F5F9` fill, `1px #CBD5E1`–`#94A3B8` border, `6px` corners, a monospace "SEGMENT" caption and the
  subnet in a monospace pill (`#F8FAFC` fill) pinned to the top corner.
- **Servers (nodes):** role colors stay distinct from each other and keep clear contrast on the light slate (mid
  saturation, not neon). Names in primary text, role/OS in secondary text; the halo behind text uses the surface
  color, not pure white.
- **Connectors:** the accent `#0369A1` for lines and arrowheads in use; idle ("not in use") lines in `#94A3B8`, dashed.
  Direction must stay obvious (arrowheads on the receiving end, both ends for two-way).
- **Protocol/port pills:** `#F8FAFC` fill, a `1px` accent-tinted border, monospace accent-colored text, so text never
  sits on a line.
- **Endpoints zone:** a band in a faint accent tint over the canvas, PC icons in slate tones, the "Endpoints" label in
  secondary text.
- **State tags** (OFF, STOPPED, NO TRAFFIC, PRIMARY DB) and the DR badge: readable on the slate surfaces; grey-out
  states must still look clearly "off".
- **Keep the mechanics:** colors stay explicit attributes inside the SVG (no CSS variables in the exported file), and
  the class names and `data-*` tags used by the skipping animation do not change.

## 5. Offline Fonts Only
- Never load fonts from the network (no Google Fonts, no CDNs, no external font URLs). Use system stacks, or font
  files bundled in the project only with a verified licence, as `CLAUDE.md` allows.
- UI text: `system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif`.
- Monospace for technical identifiers: server and segment keys, subnets, ports, protocols, step counters:
  `ui-monospace, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace`.
- RTL/LTR: where Hebrew labels (`dir="rtl"`) appear, keep identifiers, subnets, ports and protocols in `dir="ltr"`.

## 6. SysMap Domain (no quiz)
- **Architecture diagram:** the main canvas. Hovering a server, segment or connection highlights it with the accent
  and dims unrelated items (about `opacity: 0.65`).
- **Details / inspector panel:** a `#F1F5F9` block beside the diagram with sections for segments, connections,
  connected systems and skipping steps; table headers on `#E8EEF5`; monospace for identifiers; hover rows on `#DCE4EE`.
- **System-fact intake form:** form sections as blocks, list rows as inset blocks, fields as in section 2, labels in
  primary text, hints in secondary text, accent focus ring, clear error states. Keep the existing questions, buttons
  ("+ Add site", "Create skipping process", "?" help) and behavior.
- Do not invent quiz features, scoring, or question/answer feedback screens.

## 7. Layout & Motion
- Diagram and Details side by side on wide screens, stacked on narrow ones; no horizontal page scroll on phones.
- Fast, functional transitions: `150ms–200ms ease-out` for hover, focus, selection and state changes. No bouncy or
  playful animation. The skipping animation keeps its own timing.
