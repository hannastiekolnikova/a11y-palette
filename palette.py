"""
a11y-palette: turns one brand colour into a full, accessible colour palette.

    python palette.py "#e2231a"
    python palette.py "#e2231a" --name swiss-red

Creates in the "out" folder:
    <name>-poster.svg   a poster of the palette (drag it into Figma or open in a browser)
    <name>-tokens.json  design tokens (W3C format, works with Tokens Studio for Figma)
    <name>-tokens.css   CSS variables

Made by Hanna Stiekolnikova.
"""

import json
import os
import sys

STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900]
# Target lightness for each step (0 = black, 1 = white), in the OKLab colour space,
# which matches how bright colours look to people much better than RGB.
LIGHTNESS = [0.97, 0.93, 0.86, 0.77, 0.68, 0.59, 0.50, 0.42, 0.34, 0.26]
DARK_TEXT = "#141414"
WHITE = "#ffffff"


# ---------- 1. Colour conversions ----------

def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02x}" for c in rgb)


def to_linear(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def from_linear(c):
    c = c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return c * 255


def rgb_to_oklab(rgb):
    """Formula by Björn Ottosson, the author of OKLab."""
    r, g, b = (to_linear(c) for c in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (x ** (1 / 3) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab_to_linear_rgb(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def oklab_to_hex(L, a, b):
    """If the colour can't be shown on a screen, lower its saturation until it can."""
    for _ in range(60):
        rgb = oklab_to_linear_rgb(L, a, b)
        if all(-0.0005 <= c <= 1.0005 for c in rgb):
            break
        a, b = a * 0.95, b * 0.95
    return rgb_to_hex(from_linear(max(0, min(1, c))) for c in rgb)


# ---------- 2. WCAG contrast (same formula as my contrast-check tool) ----------

def luminance(hex_color):
    r, g, b = (to_linear(c) for c in hex_to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(c1, c2):
    a, b = luminance(c1), luminance(c2)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def grade(ratio):
    if ratio >= 7:
        return "AAA"
    if ratio >= 4.5:
        return "AA"
    if ratio >= 3:
        return "AA large"
    return "fail"


# ---------- 3. Build the palette ----------

def build_palette(brand_hex):
    L0, a0, b0 = rgb_to_oklab(hex_to_rgb(brand_hex))
    palette = {}
    for step, L in zip(STEPS, LIGHTNESS):
        # Very light and very dark steps get less colour, like real design systems.
        k = max(0.12, min(1, (1 - L) / 0.45, L / 0.45))
        palette[step] = oklab_to_hex(L, a0 * k, b0 * k)
    # Put the exact brand colour on the step that is closest in lightness.
    closest = min(STEPS, key=lambda s: abs(LIGHTNESS[STEPS.index(s)] - L0))
    palette[closest] = brand_hex.lower()
    return palette, closest


def pick_roles(palette, brand_step):
    """Choose which steps to use for buttons, links and backgrounds,
    so that every pair passes WCAG AA."""
    darker = [s for s in STEPS if s >= brand_step]
    primary = next((s for s in darker if contrast(WHITE, palette[s]) >= 4.5), 900)
    link = next((s for s in STEPS if contrast(palette[s], WHITE) >= 4.5), 900)
    return {
        "primary": primary,        # button background, white text on top
        "text-accent": link,       # links and accent text on white
        "surface-tint": 50,        # soft background
        "border": 200,
    }


# ---------- 4. Outputs ----------

def best_text(bg):
    """Black or white text, whichever is more readable on this background."""
    return WHITE if contrast(WHITE, bg) >= contrast(DARK_TEXT, bg) else DARK_TEXT


def make_svg(name, brand, palette, brand_step, roles):
    W, H = 1400, 1100
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Inter, Helvetica, Arial, sans-serif">',
           f'<rect width="{W}" height="{H}" fill="#f6f3ec"/>',
           f'<text x="96" y="150" font-size="76" font-weight="800" fill="{DARK_TEXT}">Accessible palette</text>',
           f'<text x="96" y="210" font-size="30" fill="#5f5f5a">From one brand colour, <tspan font-weight="700" fill="{DARK_TEXT}">{brand}</tspan>, to a full scale where every step says which text is safe on it.</text>']
    # swatches
    sw, gap, top = 112, 8, 290
    for i, s in enumerate(STEPS):
        x = 96 + i * (sw + gap)
        bg = palette[s]
        fg = best_text(bg)
        r = contrast(fg, bg)
        out.append(f'<rect x="{x}" y="{top}" width="{sw}" height="300" rx="14" fill="{bg}"/>')
        if s == brand_step:
            out.append(f'<rect x="{x - 5}" y="{top - 5}" width="{sw + 10}" height="310" rx="18" fill="none" stroke="{DARK_TEXT}" stroke-width="3"/>')
            out.append(f'<text x="{x + sw / 2}" y="{top - 18}" font-size="18" font-weight="700" text-anchor="middle" fill="{DARK_TEXT}">brand</text>')
        out.append(f'<text x="{x + 14}" y="{top + 70}" font-size="46" font-weight="700" fill="{fg}">Aa</text>')
        out.append(f'<text x="{x + 14}" y="{top + 110}" font-size="18" font-weight="700" fill="{fg}">{r:.1f}:1</text>')
        out.append(f'<text x="{x + 14}" y="{top + 134}" font-size="16" fill="{fg}">{grade(r)}</text>')
        out.append(f'<text x="{x + 14}" y="{top + 262}" font-size="22" font-weight="700" fill="{fg}">{s}</text>')
        out.append(f'<text x="{x + 14}" y="{top + 286}" font-size="15" fill="{fg}">{bg}</text>')
    # usage examples
    y = 700
    p, l, t, bd = (palette[roles[k]] for k in ("primary", "text-accent", "surface-tint", "border"))
    out += [f'<text x="96" y="{y}" font-size="30" font-weight="800" fill="{DARK_TEXT}">Safe pairs, ready to use</text>',
            f'<rect x="96" y="{y + 30}" width="300" height="64" rx="32" fill="{p}"/>',
            f'<text x="246" y="{y + 70}" font-size="22" font-weight="700" text-anchor="middle" fill="{WHITE}">Primary button</text>',
            f'<text x="96" y="{y + 130}" font-size="18" fill="#5f5f5a">{roles["primary"]} · white text {contrast(WHITE, p):.1f}:1</text>',
            f'<rect x="460" y="{y + 30}" width="380" height="64" rx="14" fill="{WHITE}"/>',
            f'<text x="484" y="{y + 70}" font-size="22" font-weight="700" fill="{l}" text-decoration="underline">Accent link on white</text>',
            f'<text x="460" y="{y + 130}" font-size="18" fill="#5f5f5a">{roles["text-accent"]} · {contrast(l, WHITE):.1f}:1</text>',
            f'<rect x="904" y="{y + 30}" width="400" height="64" rx="14" fill="{t}" stroke="{bd}" stroke-width="2"/>',
            f'<text x="928" y="{y + 70}" font-size="22" fill="{DARK_TEXT}">Body text on tinted card</text>',
            f'<text x="904" y="{y + 130}" font-size="18" fill="#5f5f5a">{roles["surface-tint"]} + border {roles["border"]} · {contrast(DARK_TEXT, t):.1f}:1</text>']
    # how it works
    out += [f'<text x="96" y="920" font-size="30" font-weight="800" fill="{DARK_TEXT}">How it works</text>',
            f'<text x="96" y="962" font-size="22" fill="{DARK_TEXT}">Evenly spaced steps in OKLab · gamut-safe colours · every step tested with white and dark text</text>']
    # footer
    out += [f'<text x="96" y="1030" font-size="20" fill="#5f5f5a">WCAG 2.2: AA needs 4.5:1 for normal text and 3:1 for large text, AAA needs 7:1. Generated with a11y-palette (Python).</text>',
            f'<text x="96" y="1062" font-size="20" font-weight="700" fill="{DARK_TEXT}">Hanna Stiekolnikova · hannastiekolnikova.github.io</text>',
            '</svg>']
    return "\n".join(out)


def make_tokens(name, palette, roles):
    tokens = {name: {str(s): {"$type": "color", "$value": palette[s]} for s in STEPS}}
    tokens[name]["role"] = {k: {"$type": "color", "$value": "{" + f"{name}.{v}" + "}"} for k, v in roles.items()}
    return tokens


def make_css(name, palette, roles):
    lines = [":root {"]
    lines += [f"  --{name}-{s}: {palette[s]};" for s in STEPS]
    lines += [f"  --{name}-{k}: var(--{name}-{v});" for k, v in roles.items()]
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return
    brand = args[0] if args[0].startswith("#") else "#" + args[0]
    name = args[args.index("--name") + 1] if "--name" in args else "brand"

    palette, brand_step = build_palette(brand)
    roles = pick_roles(palette, brand_step)

    print(f"\nPalette for {brand}  (brand colour sits on step {brand_step})\n")
    for s in STEPS:
        bg = palette[s]
        fg = best_text(bg)
        r = contrast(fg, bg)
        print(f"  {s:>3}  {bg}  {'white' if fg == WHITE else 'dark '} text  {r:5.2f}:1  {grade(r)}")
    print("\n  Roles:", ", ".join(f"{k} = {v}" for k, v in roles.items()))

    os.makedirs("out", exist_ok=True)
    files = {
        f"out/{name}-poster.svg": make_svg(name, brand, palette, brand_step, roles),
        f"out/{name}-tokens.json": json.dumps(make_tokens(name, palette, roles), indent=2),
        f"out/{name}-tokens.css": make_css(name, palette, roles),
    }
    for path, text in files.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    print("\n  Saved:", ", ".join(files))


if __name__ == "__main__":
    main()
