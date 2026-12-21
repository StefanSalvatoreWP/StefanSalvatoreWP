"""Pure-Python generator for animated seasonal lightning SVG assets (GitHub README safe)."""

from __future__ import annotations

import html
import math
from datetime import date
from typing import Any

FONT_SANS = "'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif"
FONT_MONO = "'Cascadia Code', 'Fira Code', 'JetBrains Mono', Consolas, monospace"


def _esc(value: str) -> str:
    return html.escape(value, quote=True)


def _fmt_date(d: date) -> str:
    return f"{d.strftime('%b')} {d.day:02d}"


def _intensity_opacity(intensity: str) -> tuple[float, float]:
    if intensity == "high":
        return (1.0, 0.72)
    if intensity == "soft":
        return (0.78, 0.45)
    return (0.90, 0.58)


def _glow_filter(filter_id: str, std_dev: float = 3.2) -> str:
    return (
        f'<filter id="{filter_id}" x="-40%" y="-40%" width="180%" height="180%">'
        f'<feGaussianBlur in="SourceGraphic" stdDeviation="{std_dev:.1f}" result="blur1"/>'
        f'<feGaussianBlur in="SourceGraphic" stdDeviation="{std_dev * 2.2:.1f}" result="blur2"/>'
        f'<feMerge>'
        f'<feMergeNode in="blur2"/>'
        f'<feMergeNode in="blur1"/>'
        f'<feMergeNode in="SourceGraphic"/>'
        f'</feMerge>'
        f'</filter>'
    )


def _lightning_bolt_paths() -> list[tuple[str, list[str], str, float]]:
    """Return (main_path, branches, color_role, delay_s) for hero edge bolts."""
    return [
        # Top-left jagged discharge
        (
            "M 84 8 L 118 44 L 99 58 L 142 108 L 122 119 L 172 178",
            [
                "M 118 44 L 154 56 L 174 72",
                "M 142 108 L 112 138 L 96 154",
            ],
            "primary",
            0.0,
        ),
        # Top-right jagged discharge
        (
            "M 1116 8 L 1078 48 L 1099 66 L 1048 122 L 1068 134 L 1018 190",
            [
                "M 1078 48 L 1038 62 L 1018 78",
                "M 1048 122 L 1088 152 L 1106 168",
            ],
            "secondary",
            1.1,
        ),
        # Bottom-left upward arc
        (
            "M 42 312 L 88 268 L 70 250 L 116 206 L 98 192",
            ["M 88 268 L 136 254 L 160 242"],
            "secondary",
            1.7,
        ),
        # Bottom-right upward arc
        (
            "M 1158 312 L 1106 266 L 1128 248 L 1078 202 L 1098 188",
            ["M 1106 266 L 1054 252 L 1030 240"],
            "primary",
            0.65,
        ),
        # Horizontal crackle along top edge center-left
        (
            "M 248 10 L 296 24 L 320 12 L 368 28 L 398 14 L 444 10",
            [],
            "primary",
            1.35,
        ),
        # Horizontal crackle along bottom edge center-right
        (
            "M 760 310 L 812 296 L 836 308 L 888 292 L 920 306 L 966 310",
            [],
            "secondary",
            2.15,
        ),
    ]


def _render_hex_sigil(cx: float, cy: float, r: float, color: str, cls: str) -> str:
    pts = []
    for i in range(6):
        ang = math.radians(60 * i - 30)
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    poly = " ".join(pts)
    inner_pts = []
    for i in range(6):
        ang = math.radians(60 * i)
        inner_pts.append(f"{cx + r * 0.68 * math.cos(ang):.1f},{cy + r * 0.68 * math.sin(ang):.1f}")
    poly_inner = " ".join(inner_pts)
    return (
        f'<g class="{cls}" opacity="0.28">'
        f'<polygon points="{poly}" fill="none" stroke="{color}" stroke-width="1.6"/>'
        f'<polygon points="{poly_inner}" fill="none" stroke="{color}" stroke-width="1.1" stroke-dasharray="6 4"/>'
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * 0.34:.1f}" fill="none" stroke="{color}" stroke-width="1.1"/>'
        f'</g>'
    )


def _render_particles(style: str, p: dict[str, str]) -> str:
    prim, sec, acc, core = p["primary"], p["secondary"], p["accent"], p["core"]
    nodes: list[str] = []

    if style == "doom_embers":
        nodes.append(_render_hex_sigil(225, 160, 74, prim, "sigil-spin"))
        nodes.append(_render_hex_sigil(975, 160, 74, sec, "sigil-spin-rev"))
        coords = [
            (180, 290, 3.2, prim, 0.0), (260, 275, 2.4, sec, 0.6), (340, 296, 2.8, prim, 1.2),
            (465, 285, 2.2, acc, 0.3), (735, 292, 2.6, prim, 1.5), (840, 278, 3.0, sec, 0.9),
            (920, 295, 2.2, prim, 1.8), (1020, 282, 2.8, sec, 0.4), (580, 298, 2.0, sec, 1.1),
            (640, 290, 2.5, prim, 2.0), (140, 260, 2.1, acc, 1.4), (1060, 260, 2.1, acc, 0.7),
        ]
        for idx, (x, y, r, col, dly) in enumerate(coords):
            nodes.append(
                f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" opacity="0.85" '
                f'class="ember-rise" style="animation-delay:{dly:.2f}s; animation-duration:{3.6 + (idx % 4) * 0.7:.1f}s"/>'
            )

    elif style in ("snow", "snow_stars"):
        flakes = [
            (150, 28, 2.4, 0.0), (265, 52, 1.9, 0.8), (370, 20, 2.6, 1.5), (490, 44, 1.8, 0.3),
            (615, 24, 2.2, 1.9), (740, 48, 2.5, 0.5), (855, 22, 1.9, 1.3), (970, 50, 2.3, 0.7),
            (1080, 30, 2.6, 1.1), (210, 88, 1.6, 2.1), (900, 92, 1.7, 1.6), (540, 76, 1.5, 2.5),
        ]
        for idx, (x, y, r, dly) in enumerate(flakes):
            nodes.append(
                f'<circle cx="{x}" cy="{y}" r="{r}" fill="{core}" opacity="0.72" '
                f'class="snow-fall" style="animation-delay:{dly:.2f}s; animation-duration:{5.0 + (idx % 4) * 0.8:.1f}s"/>'
            )
        if style == "snow_stars":
            for sx, sy, col, dly in [
                (235, 92, acc, 0.2), (965, 92, acc, 1.0),
                (310, 242, sec, 0.6), (890, 242, prim, 1.4),
            ]:
                nodes.append(
                    f'<path d="M {sx} {sy-10} L {sx+2.8} {sy-2.8} L {sx+10} {sy} L {sx+2.8} {sy+2.8} '
                    f'L {sx} {sy+10} L {sx-2.8} {sy+2.8} L {sx-10} {sy} L {sx-2.8} {sy-2.8} Z" '
                    f'fill="{col}" class="star-twinkle" style="animation-delay:{dly:.1f}s"/>'
                )

    elif style == "fireworks":
        for bx, by, r, col, dly in [
            (235, 118, 42, prim, 0.0), (965, 118, 42, sec, 0.8),
            (315, 232, 28, acc, 1.4), (885, 232, 28, prim, 0.4),
        ]:
            rays = []
            for i in range(10):
                ang = math.radians(36 * i)
                x1, y1 = bx + math.cos(ang) * (r * 0.28), by + math.sin(ang) * (r * 0.28)
                x2, y2 = bx + math.cos(ang) * r, by + math.sin(ang) * r
                rays.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="2" stroke-linecap="round"/>')
            nodes.append(
                f'<g class="firework-burst" style="animation-delay:{dly:.1f}s">'
                f'{"".join(rays)}'
                f'<circle cx="{bx}" cy="{by}" r="3.5" fill="{core}"/>'
                f'</g>'
            )

    elif style == "lanterns":
        for lx, ly, sc, dly in [
            (215, 252, 1.0, 0.0), (305, 224, 0.72, 1.2),
            (985, 252, 1.0, 0.6), (895, 220, 0.72, 1.8),
        ]:
            nodes.append(
                f'<g class="lantern-float" transform="translate({lx},{ly}) scale({sc})" style="animation-delay:{dly:.1f}s">'
                f'<rect x="-11" y="-15" width="22" height="28" rx="9" fill="{sec}" stroke="{prim}" stroke-width="1.8" opacity="0.88"/>'
                f'<rect x="-6" y="-18" width="12" height="4" rx="1" fill="{prim}"/>'
                f'<rect x="-5" y="13" width="10" height="4" rx="1" fill="{prim}"/>'
                f'<line x1="0" y1="17" x2="0" y2="26" stroke="{acc}" stroke-width="1.5"/>'
                f'<ellipse cx="0" cy="-1" rx="5" ry="7" fill="{acc}" opacity="0.55"/>'
                f'</g>'
            )

    elif style == "hearts":
        for hx, hy, sc, col, dly in [
            (210, 240, 0.95, prim, 0.0), (285, 195, 0.65, sec, 0.8),
            (990, 235, 0.95, sec, 0.4), (915, 190, 0.65, prim, 1.3),
        ]:
            nodes.append(
                f'<g class="ember-rise" transform="translate({hx},{hy}) scale({sc})" style="animation-delay:{dly:.1f}s; animation-duration:4.6s">'
                f'<path d="M 0 12 C -16 0 -18 -14 -8 -16 C -2 -17 0 -10 0 -10 C 0 -10 2 -17 8 -16 C 18 -14 16 0 0 12 Z" '
                f'fill="none" stroke="{col}" stroke-width="2.2" opacity="0.85"/>'
                f'</g>'
            )

    elif style == "petals":
        for px, py, col, dly in [
            (190, 48, prim, 0.0), (310, 88, acc, 0.9), (440, 32, prim, 1.8),
            (770, 40, sec, 0.4), (910, 74, prim, 1.3), (1020, 46, acc, 2.0),
            (250, 170, prim, 1.5), (950, 180, acc, 0.6),
        ]:
            nodes.append(
                f'<ellipse cx="{px}" cy="{py}" rx="7" ry="3.5" fill="{col}" opacity="0.65" '
                f'transform="rotate(24 {px} {py})" class="snow-fall" style="animation-delay:{dly:.1f}s; animation-duration:5.8s"/>'
            )

    elif style == "aurora":
        nodes.append(
            f'<path d="M 0 190 Q 300 105 600 170 T 1200 130 L 1200 220 Q 900 250 600 215 T 0 245 Z" '
            f'fill="{prim}" opacity="0.14" class="aurora-wave"/>'
        )
        nodes.append(
            f'<path d="M 0 140 Q 280 210 600 130 T 1200 180 L 1200 230 Q 900 175 600 210 T 0 195 Z" '
            f'fill="{sec}" opacity="0.12" class="aurora-wave-rev"/>'
        )

    elif style == "sun_sparks":
        for cx, cy, r in [(225, 160, 44), (975, 160, 44)]:
            rays = []
            for i in range(8):
                ang = math.radians(45 * i)
                rays.append(
                    f'<line x1="{cx + math.cos(ang)*16:.1f}" y1="{cy + math.sin(ang)*16:.1f}" '
                    f'x2="{cx + math.cos(ang)*r:.1f}" y2="{cy + math.sin(ang)*r:.1f}" '
                    f'stroke="{prim}" stroke-width="2.4" stroke-linecap="round"/>'
                )
            nodes.append(
                f'<g class="sigil-spin" opacity="0.32">'
                f'{"".join(rays)}<circle cx="{cx}" cy="{cy}" r="14" fill="none" stroke="{prim}" stroke-width="2.2"/>'
                f'</g>'
            )

    elif style == "diya_sparks":
        for cx, cy, col in [(220, 160, prim), (980, 160, sec)]:
            nodes.append(
                f'<g class="sigil-spin" opacity="0.28">'
                f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{col}" stroke-width="1.4" stroke-dasharray="10 6"/>'
                f'<circle cx="{cx}" cy="{cy}" r="36" fill="none" stroke="{acc}" stroke-width="1.2" stroke-dasharray="4 4"/>'
                f'</g>'
            )
        for sx, sy, dly in [(220, 275, 0.0), (310, 286, 0.7), (890, 286, 1.1), (980, 275, 0.4)]:
            nodes.append(
                f'<circle cx="{sx}" cy="{sy}" r="3.2" fill="{prim}" class="ember-rise" style="animation-delay:{dly:.1f}s"/>'
            )

    elif style == "haunted_orbs":
        for ox, oy, r, col, dly in [
            (215, 225, 11, sec, 0.0), (285, 108, 7, acc, 0.9),
            (985, 220, 11, prim, 0.5), (915, 106, 7, acc, 1.4),
        ]:
            nodes.append(
                f'<circle cx="{ox}" cy="{oy}" r="{r}" fill="{col}" opacity="0.45" '
                f'class="lantern-float" style="animation-delay:{dly:.1f}s"/>'
            )

    elif style == "prism_orbs":
        for ox, oy, r, col, dly in [
            (210, 140, 28, prim, 0.0), (255, 210, 18, sec, 0.8),
            (990, 140, 28, sec, 0.5), (945, 210, 18, acc, 1.2),
        ]:
            nodes.append(
                f'<circle cx="{ox}" cy="{oy}" r="{r}" fill="none" stroke="{col}" stroke-width="1.8" opacity="0.42" '
                f'class="lantern-float" style="animation-delay:{dly:.1f}s"/>'
            )

    elif style in ("embers", "solar_motes"):
        for idx, (x, y, r, col, dly) in enumerate([
            (185, 286, 2.8, prim, 0.0), (265, 272, 2.2, sec, 0.6), (365, 294, 2.5, acc, 1.3),
            (835, 290, 2.6, prim, 0.9), (935, 274, 2.4, sec, 1.6), (1015, 288, 3.0, acc, 0.3),
        ]):
            nodes.append(
                f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" opacity="0.80" '
                f'class="ember-rise" style="animation-delay:{dly:.1f}s; animation-duration:{3.8 + (idx % 3) * 0.6:.1f}s"/>'
            )

    else:  # data_streaks
        for idx, (x, y, w, col, dly) in enumerate([
            (95, 118, 86, prim, 0.0), (140, 212, 68, sec, 0.9),
            (1005, 114, 92, sec, 0.4), (990, 216, 74, acc, 1.2),
        ]):
            nodes.append(
                f'<line x1="{x}" y1="{y}" x2="{x+w}" y2="{y}" stroke="{col}" stroke-width="2" '
                f'stroke-linecap="round" opacity="0.45" class="streak-slide" style="animation-delay:{dly:.1f}s"/>'
            )

    return "\n  ".join(nodes)


def render_hero_banner(
    event: dict[str, Any],
    meta: dict[str, Any],
    active_span: tuple[date, date] | None = None,
) -> str:
    p = event["palette"]
    max_op, mid_op = _intensity_opacity(event.get("bolt_intensity", "high"))
    bolt_dur = float(event.get("bolt_speed_s", 2.8))
    edge_dur = float(event.get("edge_speed_s", 4.6))
    title = _esc(f"Hi there, I'm {meta['profile_name']}!")
    subtitle = _esc(meta["subtitle"])
    tagline = _esc(event["tagline"])
    badge = _esc(event["badge_label"])
    date_label = (
        f"{_fmt_date(active_span[0]).upper()} – {_fmt_date(active_span[1]).upper()}"
        if active_span
        else event["date_label"].upper()
    )
    pill_text = _esc(f"ACTIVE: {event['name'].upper()}  ·  {date_label}")

    bolt_svg_items: list[str] = []
    for idx, (main_d, branches, role, delay) in enumerate(_lightning_bolt_paths()):
        color = p[role]
        delay_val = delay * (bolt_dur / 2.8)
        branch_xml = "".join(
            f'<path d="{b}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" opacity="0.85"/>'
            for b in branches
        )
        bolt_svg_items.append(
            f'<g class="bolt-flash bolt-{idx % 3}" style="animation-duration:{bolt_dur:.2f}s; animation-delay:{delay_val:.2f}s">'
            f'<path d="{main_d}" fill="none" stroke="{color}" stroke-width="5.2" stroke-linecap="round" stroke-linejoin="round" filter="url(#boltGlow)" opacity="0.85"/>'
            f'{branch_xml}'
            f'<path d="{main_d}" fill="none" stroke="{p["core"]}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</g>'
        )
    bolts_xml = "\n  ".join(bolt_svg_items)
    particles_xml = _render_particles(event.get("particle_style", "data_streaks"), p)

    # Perimeter of rect(x=8,y=8,w=1184,h=304,rx=18) is roughly 2*(1184+304)-16 ≈ 2944
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="320" viewBox="0 0 1200 320" role="img" aria-label="{title} - {badge}">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['bg_deep']}"/>
      <stop offset="50%" stop-color="{p['bg_mid']}"/>
      <stop offset="100%" stop-color="{p['bg_deep']}"/>
    </linearGradient>
    <radialGradient id="auraLeft" cx="16%" cy="28%" r="48%">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{p['primary']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auraRight" cx="84%" cy="72%" r="48%">
      <stop offset="0%" stop-color="{p['secondary']}" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="{p['secondary']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="auraCenter" cx="50%" cy="48%" r="40%">
      <stop offset="0%" stop-color="{p['accent']}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{p['accent']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="edgeBeamA" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="30%" stop-color="{p['primary']}"/>
      <stop offset="50%" stop-color="{p['core']}"/>
      <stop offset="70%" stop-color="{p['edge_glow']}"/>
      <stop offset="100%" stop-color="{p['edge_glow']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="edgeBeamB" x1="100%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{p['secondary']}" stop-opacity="0"/>
      <stop offset="35%" stop-color="{p['secondary']}"/>
      <stop offset="55%" stop-color="{p['core']}"/>
      <stop offset="80%" stop-color="{p['accent']}"/>
      <stop offset="100%" stop-color="{p['accent']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['text_main']}"/>
      <stop offset="50%" stop-color="{p['core']}"/>
      <stop offset="100%" stop-color="{p['text_muted']}"/>
    </linearGradient>
    <linearGradient id="underlineGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="25%" stop-color="{p['primary']}"/>
      <stop offset="50%" stop-color="{p['core']}"/>
      <stop offset="75%" stop-color="{p['secondary']}"/>
      <stop offset="100%" stop-color="{p['secondary']}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="cyberGrid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="{p['primary']}" stroke-width="0.6" stroke-opacity="0.09"/>
    </pattern>
    <clipPath id="cardClip">
      <rect x="8" y="8" width="1184" height="304" rx="18"/>
    </clipPath>
    {_glow_filter("boltGlow", 3.0)}
    {_glow_filter("edgeGlow", 2.6)}
    {_glow_filter("titleGlow", 1.2)}
  </defs>
  <style>
    @keyframes edgeRunA {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: -2944; }}
    }}
    @keyframes edgeRunB {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: 2944; }}
    }}
    @keyframes boltStrike0 {{
      0%, 100% {{ opacity: 0.22; }}
      6% {{ opacity: {max_op:.2f}; }}
      9% {{ opacity: 0.14; }}
      13% {{ opacity: {max_op:.2f}; }}
      20% {{ opacity: 0.12; }}
      58% {{ opacity: 0.18; }}
      61% {{ opacity: {mid_op:.2f}; }}
      66% {{ opacity: 0.16; }}
    }}
    @keyframes boltStrike1 {{
      0%, 100% {{ opacity: 0.18; }}
      18% {{ opacity: 0.14; }}
      21% {{ opacity: {max_op:.2f}; }}
      25% {{ opacity: 0.24; }}
      28% {{ opacity: {max_op:.2f}; }}
      36% {{ opacity: 0.14; }}
      78% {{ opacity: {mid_op:.2f}; }}
      84% {{ opacity: 0.16; }}
    }}
    @keyframes boltStrike2 {{
      0%, 100% {{ opacity: 0.20; }}
      38% {{ opacity: 0.12; }}
      41% {{ opacity: {max_op:.2f}; }}
      44% {{ opacity: 0.10; }}
      47% {{ opacity: {mid_op:.2f}; }}
      55% {{ opacity: 0.15; }}
    }}
    @keyframes auraPulse {{
      0%, 100% {{ opacity: 0.72; }}
      50% {{ opacity: 1.0; }}
    }}
    @keyframes dotPulse {{
      0%, 100% {{ opacity: 0.55; transform: scale(0.92); }}
      50% {{ opacity: 1.0; transform: scale(1.22); }}
    }}
    @keyframes emberRise {{
      0% {{ transform: translateY(0px); opacity: 0; }}
      18% {{ opacity: 0.92; }}
      80% {{ opacity: 0.65; }}
      100% {{ transform: translateY(-195px); opacity: 0; }}
    }}
    @keyframes snowFall {{
      0% {{ transform: translate(0px, -12px); opacity: 0; }}
      15% {{ opacity: 0.85; }}
      85% {{ opacity: 0.65; }}
      100% {{ transform: translate(18px, 240px); opacity: 0; }}
    }}
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.25; transform: scale(0.7); }}
      50% {{ opacity: 1.0; transform: scale(1.2); }}
    }}
    @keyframes fireworkBurst {{
      0%, 100% {{ opacity: 0.08; transform: scale(0.35); }}
      22% {{ opacity: 0.92; transform: scale(1.0); }}
      48% {{ opacity: 0.15; transform: scale(1.25); }}
    }}
    @keyframes lanternFloat {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-14px); }}
    }}
    @keyframes spinSlow {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spinSlowRev {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes auroraShift {{
      0%, 100% {{ transform: translateX(-18px); opacity: 0.14; }}
      50% {{ transform: translateX(18px); opacity: 0.28; }}
    }}
    @keyframes streakSlide {{
      0%, 100% {{ opacity: 0.15; transform: translateX(-16px); }}
      50% {{ opacity: 0.72; transform: translateX(16px); }}
    }}
    @keyframes barPulse {{
      0%, 100% {{ opacity: 0.78; }}
      50% {{ opacity: 1.0; }}
    }}
    .edge-a {{ stroke-dasharray: 420 1052; animation: edgeRunA {edge_dur:.2f}s linear infinite; }}
    .edge-b {{ stroke-dasharray: 340 1132; animation: edgeRunB {edge_dur * 1.18:.2f}s linear infinite; }}
    .bolt-0 {{ animation-name: boltStrike0; animation-iteration-count: infinite; animation-timing-function: linear; }}
    .bolt-1 {{ animation-name: boltStrike1; animation-iteration-count: infinite; animation-timing-function: linear; }}
    .bolt-2 {{ animation-name: boltStrike2; animation-iteration-count: infinite; animation-timing-function: linear; }}
    .aura {{ animation: auraPulse 4.4s ease-in-out infinite; }}
    .live-dot {{ transform-box: fill-box; transform-origin: center; animation: dotPulse 1.6s ease-in-out infinite; }}
    .ember-rise {{ animation: emberRise 4.2s ease-out infinite; }}
    .snow-fall {{ animation: snowFall 5.6s linear infinite; }}
    .star-twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 2.6s ease-in-out infinite; }}
    .firework-burst {{ transform-box: fill-box; transform-origin: center; animation: fireworkBurst 3.6s ease-out infinite; }}
    .lantern-float {{ animation: lanternFloat 4.2s ease-in-out infinite; }}
    .sigil-spin {{ transform-box: fill-box; transform-origin: center; animation: spinSlow 24s linear infinite; }}
    .sigil-spin-rev {{ transform-box: fill-box; transform-origin: center; animation: spinSlowRev 28s linear infinite; }}
    .aurora-wave {{ animation: auroraShift 6s ease-in-out infinite; }}
    .aurora-wave-rev {{ animation: auroraShift 7.5s ease-in-out infinite reverse; }}
    .streak-slide {{ animation: streakSlide 2.6s ease-in-out infinite; }}
    .underline-beam {{ animation: barPulse 2.0s ease-in-out infinite; }}
  </style>

  <!-- Main obsidian background clipped to rounded frame -->
  <g clip-path="url(#cardClip)">
    <rect x="8" y="8" width="1184" height="304" fill="url(#bgGrad)"/>
    <rect x="8" y="8" width="1184" height="304" fill="url(#cyberGrid)"/>
    <g class="aura">
      <rect x="8" y="8" width="1184" height="304" fill="url(#auraLeft)"/>
      <rect x="8" y="8" width="1184" height="304" fill="url(#auraRight)"/>
      <rect x="8" y="8" width="1184" height="304" fill="url(#auraCenter)"/>
    </g>

    <!-- Seasonal particles & geometric motifs -->
    {particles_xml}

    <!-- Subtle inner tech scanlines -->
    <line x1="220" y1="62" x2="980" y2="62" stroke="{p['primary']}" stroke-width="0.8" stroke-opacity="0.18"/>
    <line x1="220" y1="258" x2="980" y2="258" stroke="{p['secondary']}" stroke-width="0.8" stroke-opacity="0.18"/>

    <!-- Lightning bolts crackling inward from edges -->
    {bolts_xml}
  </g>

  <!-- Base border frame -->
  <rect x="8" y="8" width="1184" height="304" rx="18" fill="none" stroke="{p['primary']}" stroke-width="1.4" stroke-opacity="0.34"/>

  <!-- Animated dual chasing lightning edge beams -->
  <rect x="8" y="8" width="1184" height="304" rx="18" fill="none" stroke="url(#edgeBeamA)" stroke-width="3.6" filter="url(#edgeGlow)" class="edge-a"/>
  <rect x="8" y="8" width="1184" height="304" rx="18" fill="none" stroke="url(#edgeBeamB)" stroke-width="2.4" class="edge-b"/>

  <!-- High-voltage corner L-brackets -->
  <g fill="none" stroke="{p['core']}" stroke-width="2.6" stroke-linecap="round" filter="url(#edgeGlow)" opacity="0.92">
    <path d="M 10 50 L 10 26 Q 10 10 26 10 L 54 10"/>
    <path d="M 1146 10 L 1174 10 Q 1190 10 1190 26 L 1190 50"/>
    <path d="M 10 270 L 10 294 Q 10 310 26 310 L 54 310"/>
    <path d="M 1146 310 L 1174 310 Q 1190 310 1190 294 L 1190 270"/>
  </g>

  <!-- Centerpiece content -->
  <g text-anchor="middle">
    <!-- Active event status pill -->
    <g transform="translate(600, 62)">
      <rect x="-252" y="-16" width="504" height="32" rx="16" fill="{p['bg_panel']}" fill-opacity="0.88" stroke="{p['primary']}" stroke-width="1.2" stroke-opacity="0.65"/>
      <circle cx="-228" cy="0" r="5" fill="{p['primary']}" filter="url(#edgeGlow)" class="live-dot"/>
      <text x="6" y="4.5" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="1.6" fill="{p['text_muted']}">{pill_text}</text>
    </g>

    <!-- Hero Title -->
    <text x="600" y="156" font-family="{FONT_SANS}" font-size="56" font-weight="800" letter-spacing="0.5" fill="url(#titleGrad)" filter="url(#titleGlow)">{title}</text>

    <!-- Electric lightning underline -->
    <rect x="330" y="175" width="540" height="3.2" rx="1.6" fill="url(#underlineGrad)" filter="url(#edgeGlow)" class="underline-beam"/>

    <!-- Subtitle -->
    <text x="600" y="213" font-family="{FONT_SANS}" font-size="20.5" font-weight="500" letter-spacing="0.8" fill="{p['text_main']}" opacity="0.94">{subtitle}</text>

    <!-- Seasonal edition tagline -->
    <g transform="translate(600, 258)">
      <path d="M -255 -8 L -246 0 L -255 8" fill="none" stroke="{p['primary']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 255 -8 L 246 0 L 255 8" fill="none" stroke="{p['secondary']}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
      <text x="0" y="4.5" font-family="{FONT_MONO}" font-size="13" font-weight="700" letter-spacing="2.4" fill="{p['secondary']}">{tagline}</text>
    </g>
  </g>
</svg>'''


def render_status_strip(
    event: dict[str, Any],
    active_span: tuple[date, date],
    next_date: date,
    next_event: dict[str, Any],
    as_of: date,
) -> str:
    p = event["palette"]
    np_ = next_event["palette"]
    edge_dur = float(event.get("edge_speed_s", 4.6))
    days_left = max(1, (next_date - as_of).days)
    left_label = _esc(f"ACTIVE  ·  {event['name'].upper()} ({_fmt_date(active_span[0])} – {_fmt_date(active_span[1])})")
    right_label = _esc(f"NEXT: {next_event['short_name'].upper()}  ·  {_fmt_date(next_date)} (in {days_left}d)")

    swatches = [p["primary"], p["secondary"], p["accent"], p["edge_glow"]]
    swatch_xml = "".join(
        f'<rect x="{556 + i * 24}" y="27" width="16" height="16" rx="4" fill="{col}" stroke="{p["core"]}" stroke-opacity="0.45" stroke-width="0.9"/>'
        for i, col in enumerate(swatches)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="70" viewBox="0 0 1200 70" role="img" aria-label="Seasonal Status: {left_label} | {right_label}">
  <defs>
    <linearGradient id="stripBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['bg_deep']}"/>
      <stop offset="50%" stop-color="{p['bg_panel']}"/>
      <stop offset="100%" stop-color="{p['bg_deep']}"/>
    </linearGradient>
    <linearGradient id="stripBeam" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="40%" stop-color="{p['primary']}"/>
      <stop offset="55%" stop-color="{p['core']}"/>
      <stop offset="85%" stop-color="{np_['primary']}"/>
      <stop offset="100%" stop-color="{np_['primary']}" stop-opacity="0"/>
    </linearGradient>
    {_glow_filter("sGlow", 2.0)}
  </defs>
  <style>
    @keyframes stripRun {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: -2480; }}
    }}
    .strip-edge {{ stroke-dasharray: 280 960; animation: stripRun {edge_dur:.2f}s linear infinite; }}
  </style>
  <rect x="8" y="8" width="1184" height="54" rx="12" fill="url(#stripBg)" stroke="{p['primary']}" stroke-opacity="0.32" stroke-width="1.2"/>
  <rect x="8" y="8" width="1184" height="54" rx="12" fill="none" stroke="url(#stripBeam)" stroke-width="2.4" filter="url(#sGlow)" class="strip-edge"/>
  <circle cx="34" cy="35" r="5" fill="{p['primary']}" filter="url(#sGlow)"/>
  <text x="52" y="39.5" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="1.0" fill="{p['text_main']}">{left_label}</text>
  {swatch_xml}
  <line x1="680" y1="22" x2="680" y2="48" stroke="{p['primary']}" stroke-opacity="0.28" stroke-width="1"/>
  <circle cx="712" cy="35" r="4.5" fill="{np_['primary']}" opacity="0.92"/>
  <text x="728" y="39.5" font-family="{FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.9" fill="{np_['primary']}">{right_label}</text>
  <text x="1168" y="39.5" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" letter-spacing="0.8" fill="{p['text_muted']}" opacity="0.85">AUTO 00:05 PHT</text>
</svg>'''


def render_edge_divider(event: dict[str, Any]) -> str:
    p = event["palette"]
    bolt_dur = float(event.get("bolt_speed_s", 2.8))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="44" viewBox="0 0 1200 44" role="img" aria-label="Lightning Divider">
  <defs>
    <linearGradient id="divBase" gradientUnits="userSpaceOnUse" x1="20" y1="22" x2="1180" y2="22">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="18%" stop-color="{p['primary']}" stop-opacity="0.65"/>
      <stop offset="50%" stop-color="{p['secondary']}" stop-opacity="0.92"/>
      <stop offset="82%" stop-color="{p['primary']}" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="{p['primary']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="divPulseL" gradientUnits="userSpaceOnUse" x1="20" y1="22" x2="578" y2="22">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{p['core']}"/>
      <stop offset="100%" stop-color="{p['primary']}" stop-opacity="0.4"/>
    </linearGradient>
    <linearGradient id="divPulseR" gradientUnits="userSpaceOnUse" x1="1180" y1="22" x2="622" y2="22">
      <stop offset="0%" stop-color="{p['secondary']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{p['core']}"/>
      <stop offset="100%" stop-color="{p['secondary']}" stop-opacity="0.4"/>
    </linearGradient>
    {_glow_filter("dGlow", 2.4)}
  </defs>
  <style>
    @keyframes beamL {{
      0% {{ stroke-dashoffset: 560; }}
      100% {{ stroke-dashoffset: -120; }}
    }}
    @keyframes beamR {{
      0% {{ stroke-dashoffset: 560; }}
      100% {{ stroke-dashoffset: -120; }}
    }}
    @keyframes arcFlicker {{
      0%, 100% {{ opacity: 0.25; }}
      8% {{ opacity: 1.0; }}
      14% {{ opacity: 0.18; }}
      19% {{ opacity: 0.92; }}
      32% {{ opacity: 0.20; }}
    }}
    .pulse-l {{ stroke-dasharray: 120 560; animation: beamL {bolt_dur * 1.1:.2f}s linear infinite; }}
    .pulse-r {{ stroke-dasharray: 120 560; animation: beamR {bolt_dur * 1.1:.2f}s linear infinite; }}
    .arc {{ animation: arcFlicker {bolt_dur:.2f}s linear infinite; }}
  </style>
  <!-- Base conduit line -->
  <rect x="20" y="21" width="1160" height="2" rx="1" fill="url(#divBase)"/>
  <!-- Chasing high-voltage pulses -->
  <line x1="20" y1="22" x2="578" y2="22" stroke="{p['core']}" stroke-width="2.8" stroke-linecap="round" class="pulse-l"/>
  <line x1="1180" y1="22" x2="622" y2="22" stroke="{p['core']}" stroke-width="2.8" stroke-linecap="round" class="pulse-r"/>
  <!-- Jagged edge crackles -->
  <path d="M 430 22 L 456 14 L 474 28 L 496 15 L 518 26 L 542 18 L 570 22" fill="none" stroke="{p['primary']}" stroke-width="1.8" filter="url(#dGlow)" class="arc"/>
  <path d="M 770 22 L 744 29 L 724 15 L 702 28 L 682 17 L 658 26 L 630 22" fill="none" stroke="{p['secondary']}" stroke-width="1.8" filter="url(#dGlow)" class="arc" style="animation-delay:0.8s"/>
  <!-- Terminal nodes -->
  <circle cx="28" cy="22" r="3.5" fill="{p['primary']}" filter="url(#dGlow)"/>
  <circle cx="1172" cy="22" r="3.5" fill="{p['secondary']}" filter="url(#dGlow)"/>
  <!-- Center lightning emblem -->
  <polygon points="600,4 618,22 600,40 582,22" fill="{p['bg_panel']}" stroke="{p['primary']}" stroke-width="1.8" filter="url(#dGlow)"/>
  <path d="M 603 10 L 594 23 L 601 23 L 597 34 L 607 20 L 600 20 Z" fill="{p['core']}" filter="url(#dGlow)"/>
</svg>'''


def render_edge_rail(event: dict[str, Any], reverse: bool = False) -> str:
    """Thin high-voltage animated edge rail for framing GIFs and project blocks."""
    p = event["palette"]
    dur = float(event.get("edge_speed_s", 4.6)) * 0.8
    direction = "1" if not reverse else "-1"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="16" viewBox="0 0 1200 16" role="img" aria-label="Animated Lightning Edge Rail">
  <defs>
    <linearGradient id="railTrack" gradientUnits="userSpaceOnUse" x1="20" y1="8" x2="1180" y2="8">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="20%" stop-color="{p['primary']}" stop-opacity="0.62"/>
      <stop offset="50%" stop-color="{p['accent']}" stop-opacity="0.95"/>
      <stop offset="80%" stop-color="{p['secondary']}" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="{p['secondary']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="railBolt" gradientUnits="userSpaceOnUse" x1="20" y1="8" x2="1180" y2="8">
      <stop offset="0%" stop-color="{p['primary']}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{p['primary']}"/>
      <stop offset="50%" stop-color="{p['core']}"/>
      <stop offset="55%" stop-color="{p['secondary']}"/>
      <stop offset="100%" stop-color="{p['secondary']}" stop-opacity="0"/>
    </linearGradient>
    {_glow_filter("rGlow", 1.8)}
  </defs>
  <style>
    @keyframes railRun {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: {int(direction) * -1200}; }}
    }}
    .rail-run {{ stroke-dasharray: 240 960; animation: railRun {dur:.2f}s linear infinite; }}
  </style>
  <rect x="20" y="7" width="1160" height="2" rx="1" fill="url(#railTrack)"/>
  <line x1="20" y1="8" x2="1180" y2="8" stroke="{p['core']}" stroke-width="2.6" stroke-linecap="round" class="rail-run"/>
  <circle cx="24" cy="8" r="2.8" fill="{p['primary']}" filter="url(#rGlow)"/>
  <circle cx="1176" cy="8" r="2.8" fill="{p['secondary']}" filter="url(#rGlow)"/>
</svg>'''


def render_section_header(event: dict[str, Any], code: str, title: str, subtitle_tag: str) -> str:
    p = event["palette"]
    edge_dur = float(event.get("edge_speed_s", 4.6))
    t_esc = _esc(title.upper())
    c_esc = _esc(code)
    s_esc = _esc(subtitle_tag.upper())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="62" viewBox="0 0 1200 62" role="img" aria-label="{t_esc}">
  <defs>
    <linearGradient id="hdrBg" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['bg_mid']}"/>
      <stop offset="48%" stop-color="{p['bg_panel']}"/>
      <stop offset="100%" stop-color="{p['bg_deep']}"/>
    </linearGradient>
    <linearGradient id="hdrLine" gradientUnits="userSpaceOnUse" x1="26" y1="54" x2="1190" y2="54">
      <stop offset="0%" stop-color="{p['primary']}"/>
      <stop offset="50%" stop-color="{p['secondary']}"/>
      <stop offset="100%" stop-color="{p['primary']}" stop-opacity="0.15"/>
    </linearGradient>
    {_glow_filter("hGlow", 2.0)}
  </defs>
  <style>
    @keyframes hdrSweep {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: -1190; }}
    }}
    @keyframes boltTick {{
      0%, 100% {{ opacity: 0.4; }}
      14% {{ opacity: 1.0; }}
      22% {{ opacity: 0.28; }}
      28% {{ opacity: 0.95; }}
      42% {{ opacity: 0.35; }}
    }}
    .hdr-sweep {{ stroke-dasharray: 220 970; animation: hdrSweep {edge_dur:.2f}s linear infinite; }}
    .hdr-tick {{ animation: boltTick {event.get('bolt_speed_s', 2.8):.2f}s linear infinite; }}
  </style>
  <path d="M 10 8 L 1172 8 L 1190 26 L 1190 54 L 26 54 L 10 38 Z" fill="url(#hdrBg)" stroke="{p['primary']}" stroke-opacity="0.34" stroke-width="1.2"/>
  <rect x="10" y="8" width="6" height="30" fill="{p['primary']}" filter="url(#hGlow)"/>
  <rect x="26" y="53" width="1164" height="2" rx="1" fill="url(#hdrLine)"/>
  <line x1="26" y1="54" x2="1190" y2="54" stroke="{p['core']}" stroke-width="2.4" stroke-linecap="round" class="hdr-sweep"/>
  <!-- Corner lightning glyph -->
  <path d="M 46 18 L 35 33 L 43 33 L 39 45 L 52 29 L 44 29 Z" fill="{p['primary']}" filter="url(#hGlow)" class="hdr-tick"/>
  <text x="68" y="38" font-family="{FONT_SANS}" font-size="22" font-weight="800" letter-spacing="1.6" fill="{p['text_main']}">{t_esc}</text>
  <text x="1164" y="35.5" text-anchor="end" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" letter-spacing="1.5" fill="{p['text_muted']}">{c_esc} // {s_esc}</text>
</svg>'''


def render_footer_banner(event: dict[str, Any], meta: dict[str, Any]) -> str:
    p = event["palette"]
    edge_dur = float(event.get("edge_speed_s", 4.6))
    bolt_dur = float(event.get("bolt_speed_s", 2.8))
    label = _esc(f"{meta['profile_name'].upper()}  ·  ENGINEERED WITH LIGHTNING  ·  {event['badge_label']}")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="126" viewBox="0 0 1200 126" role="img" aria-label="{label}">
  <defs>
    <linearGradient id="ftBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{p['bg_deep']}"/>
      <stop offset="50%" stop-color="{p['bg_mid']}"/>
      <stop offset="100%" stop-color="{p['bg_deep']}"/>
    </linearGradient>
    <linearGradient id="ftWave" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{p['primary']}"/>
      <stop offset="50%" stop-color="{p['secondary']}"/>
      <stop offset="100%" stop-color="{p['accent']}"/>
    </linearGradient>
    {_glow_filter("fGlow", 2.6)}
  </defs>
  <style>
    @keyframes crestRun {{
      from {{ stroke-dashoffset: 0; }}
      to {{ stroke-dashoffset: -1240; }}
    }}
    @keyframes boltF {{
      0%, 100% {{ opacity: 0.28; }}
      12% {{ opacity: 1.0; }}
      18% {{ opacity: 0.20; }}
      24% {{ opacity: 0.88; }}
      38% {{ opacity: 0.22; }}
    }}
    .crest-run {{ stroke-dasharray: 260 980; animation: crestRun {edge_dur:.2f}s linear infinite; }}
    .ft-bolt {{ animation: boltF {bolt_dur:.2f}s linear infinite; }}
  </style>
  <path d="M 8 52 Q 210 10 420 48 T 840 44 T 1192 38 L 1192 106 Q 1192 118 1180 118 L 20 118 Q 8 118 8 106 Z" fill="url(#ftBg)" stroke="{p['primary']}" stroke-opacity="0.28" stroke-width="1.2"/>
  <path d="M 8 52 Q 210 10 420 48 T 840 44 T 1192 38" fill="none" stroke="url(#ftWave)" stroke-width="2.6" filter="url(#fGlow)"/>
  <path d="M 8 52 Q 210 10 420 48 T 840 44 T 1192 38" fill="none" stroke="{p['core']}" stroke-width="2.2" filter="url(#fGlow)" class="crest-run"/>
  <path d="M 96 106 L 130 78 L 118 68 L 154 44" fill="none" stroke="{p['primary']}" stroke-width="1.8" filter="url(#fGlow)" class="ft-bolt"/>
  <path d="M 1104 106 L 1068 76 L 1082 66 L 1044 42" fill="none" stroke="{p['secondary']}" stroke-width="1.8" filter="url(#fGlow)" class="ft-bolt" style="animation-delay:0.9s"/>
  <text x="600" y="84" text-anchor="middle" font-family="{FONT_MONO}" font-size="13.5" font-weight="700" letter-spacing="2.2" fill="{p['text_muted']}">{label}</text>
  <rect x="220" y="103" width="760" height="1.6" rx="0.8" fill="{p['primary']}" fill-opacity="0.35"/>
  <line x1="220" y1="104" x2="980" y2="104" stroke="{p['core']}" stroke-width="2.0" stroke-linecap="round" class="crest-run"/>
</svg>'''


def render_mini_preview_svg(event: dict[str, Any]) -> str:
    """Compact static lightning preview card SVG embedded inside the PDF calendar."""
    p = event["palette"]
    tag = _esc(event["badge_label"])
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 48" width="220" height="48">'
        f'<defs>'
        f'<linearGradient id="mg-{event["id"]}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{p["bg_deep"]}"/>'
        f'<stop offset="55%" stop-color="{p["bg_mid"]}"/>'
        f'<stop offset="100%" stop-color="{p["bg_deep"]}"/>'
        f'</linearGradient>'
        f'<linearGradient id="mb-{event["id"]}" x1="0%" y1="0%" x2="100%" y2="0%">'
        f'<stop offset="0%" stop-color="{p["primary"]}"/>'
        f'<stop offset="50%" stop-color="{p["core"]}"/>'
        f'<stop offset="100%" stop-color="{p["secondary"]}"/>'
        f'</linearGradient>'
        f'</defs>'
        f'<rect x="1.5" y="1.5" width="217" height="45" rx="8" fill="url(#mg-{event["id"]})" stroke="url(#mb-{event["id"]})" stroke-width="2"/>'
        f'<path d="M 10 8 L 24 20 L 18 25 L 34 40" fill="none" stroke="{p["primary"]}" stroke-width="2.2" stroke-linecap="round"/>'
        f'<path d="M 10 8 L 24 20 L 18 25 L 34 40" fill="none" stroke="{p["core"]}" stroke-width="0.9" stroke-linecap="round"/>'
        f'<path d="M 210 8 L 196 20 L 202 25 L 186 40" fill="none" stroke="{p["secondary"]}" stroke-width="2.2" stroke-linecap="round"/>'
        f'<path d="M 210 8 L 196 20 L 202 25 L 186 40" fill="none" stroke="{p["core"]}" stroke-width="0.9" stroke-linecap="round"/>'
        f'<text x="110" y="28" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="1.2" fill="{p["text_main"]}">{tag}</text>'
        f'</svg>'
    )
