---
name: ui-design-workflow
description: Staged design workflow with strict quality checks for front ends in plain HTML, CSS and JavaScript. Use whenever the user asks to design, build, redesign or review a dashboard, data tool, website, landing page, mobile app screen or game screen, even if they only say "make a page", "make this look better" or "UI". Use it instead of general frontend design guidance when code will be delivered.
---

# UI design workflow

Deliver front ends that look deliberately designed and have been checked in a real browser. The work goes in stages, because a wrong direction is cheap to fix as a wireframe and expensive to fix as code.

## Defaults

- Plain HTML, CSS and JavaScript, no framework or build step, unless the user asks otherwise or the existing project already uses one. A single `index.html` is fine for one screen.
- A small library from a CDN is acceptable when it saves real work (for example charts). Say that you added it.
- Design tokens (colour, type, spacing, radius) are CSS variables in `:root`, so the look can be changed in one place.

## Stage 1: Brief

Settle four things: the surface (dashboard, website, mobile or game screen), the audience, the one main job of the screen, and the real content or data. Infer what you can from the request and files, and ask only for what would change the design. If data is missing, use realistic sample data and label it as sample.

Then read `references/surfaces.md` for the matching surface and `references/style.md` for the style direction.

## Stage 2: Direction (stop for approval)

Show, without writing code:

1. A text wireframe for desktop and for 360px mobile (mobile only for app and game screens).
2. Tokens: 4 to 6 named hex colours, typefaces and their roles, spacing unit.
3. The style reference you are borrowing from and which quality of it.
4. One memorable element. Everything else stays quiet.

Offer a second direction when the brief leaves the look open. Wait for a yes before building.

Skip the wait for a small change to an existing screen, when the user says to just build it, or when nobody is there to answer. In those cases state the direction in a few lines and continue.

## Stage 3: Build

Build to the approved plan. Include the states people actually hit: loading, empty, error, long text, and large numbers. Use semantic elements (`button`, `nav`, `main`, `label`, `th`) since they give keyboard and screen reader behaviour for free.

## Stage 4: Check (required before delivery)

Run the checker on every page:

```bash
python <skill-dir>/scripts/ui_check.py path/to/index.html --out ui-report
```

Add `--mobile-only` for app and game screens. It needs Playwright (`pip install playwright && playwright install chromium`).

- Fix every FAIL, then run it again.
- Fix each WARN or say why it stays.
- Open every screenshot and look at it. The script cannot judge alignment, hierarchy, clipping inside containers, or whether the page looks generic.
- Click through the main interaction in the browser. The script only loads the page.

If the checker cannot run, say so plainly and do not claim the page was verified.

## Stage 5: Critique and deliver

Compare the screenshots with the approved direction and ask:

- Is the main job obvious within five seconds?
- Would this look the same for any other product? If so, change the part that is generic.
- What can be removed?

Deliver the files with a short note: what was built, check results (counts of fail and warn, what remains), and anything not verified, such as real devices, other browsers or live data.