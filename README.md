# a11y-palette

**Turn one brand colour into a full, accessible colour palette.** Every step tells you which text colour is safe on it, and the tool picks button, link and background colours that pass WCAG 2.2 AA.

![Accessible palette for #e2231a](out/swiss-red-poster.png)

## Why
Brand colours are often chosen for looks, not for readability. A designer then guesses lighter and darker shades and checks contrast one by one. This tool does it in one step, in pure Python with no extra packages.

## What you get
Run it once and the `out` folder gets three files:
- `<name>-poster.svg`: a poster of the palette. Drag it into Figma, it stays editable
- `<name>-tokens.json`: design tokens in the W3C format (works with Tokens Studio for Figma)
- `<name>-tokens.css`: ready-to-use CSS variables

## Usage
```
python palette.py "#e2231a" --name swiss-red
```

## How it works
1. Converts the brand colour to **OKLab**, a colour space where equal steps look equally different to the human eye
2. Builds 10 steps (50 to 900) by changing lightness and softening colour at the extremes, keeping every colour inside what a screen can show
3. Tests each step with white and dark text using the official WCAG formula
4. Picks safe roles: primary button, accent text on white, tinted background and border

## An interesting result
For Google-style green `#0f9d58`, white text only reaches 3.5:1, so the brand colour itself can't be a button with white text. The tool moves the primary role one step darker to `600` (5.6:1). See `out/green-poster.png`.

## Related
- [contrast-check](https://github.com/hannastiekolnikova/contrast-check): checks any colour pair
- [Trust Kit](https://hannastiekolnikova.github.io/trust-kit/): accessible React components for AI interfaces

Made by [Hanna Stiekolnikova](https://hannastiekolnikova.github.io).
