"""Generate seasonal lightning SVG assets and update dynamic README.md sections."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from seasonal_core import (  # noqa: E402
    ROOT_DIR,
    active_span_for_date,
    find_next_transition,
    get_event_by_id,
    load_config,
    local_today,
    resolve_event,
)
from svg_builder import (  # noqa: E402
    render_edge_divider,
    render_edge_rail,
    render_footer_banner,
    render_hero_banner,
    render_section_header,
    render_status_strip,
)

ASSETS_DIR = ROOT_DIR / "assets"
README_PATH = ROOT_DIR / "README.md"

START_HERO = "<!-- SEASONAL:HERO:START -->"
END_HERO = "<!-- SEASONAL:HERO:END -->"
START_BADGES = "<!-- SEASONAL:BADGES:START -->"
END_BADGES = "<!-- SEASONAL:BADGES:END -->"
START_STATS = "<!-- SEASONAL:STATS:START -->"
END_STATS = "<!-- SEASONAL:STATS:END -->"
START_FOOTER = "<!-- SEASONAL:FOOTER:START -->"
END_FOOTER = "<!-- SEASONAL:FOOTER:END -->"


def _hex(value: str) -> str:
    return value.lstrip("#")


def _replace_marker_block(text: str, start_marker: str, end_marker: str, replacement: str) -> str:
    pattern = re.compile(
        re.escape(start_marker) + r".*?" + re.escape(end_marker),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise ValueError(f"Missing marker pair in README.md: {start_marker} ... {end_marker}")
    return pattern.sub(f"{start_marker}\n{replacement}\n{end_marker}", text, count=1)


def _build_hero_block(event: dict, meta: dict) -> str:
    prim = _hex(event["palette"]["primary"])
    lines_param = ";".join(quote(line, safe="") for line in meta["typing_lines"])
    typing_url = (
        f"https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=21"
        f"&pause=1000&color={prim}&center=true&vCenter=true&width=580&height=46&lines={lines_param}"
    )
    return (
        f'<div align="center">\n'
        f'  <img src="./assets/hero-banner.svg" alt="Hi there, I\'m {meta["profile_name"]}! - {event["name"]}" width="100%" />\n'
        f'</div>\n\n'
        f'<div align="center">\n'
        f'  <img src="./assets/status-strip.svg" alt="Active Seasonal Event &amp; Next Transition" width="100%" />\n'
        f'</div>\n\n'
        f'<div align="center">\n'
        f'  <img src="{typing_url}" alt="Typing SVG" />\n'
        f'</div>\n\n'
        f'<div align="center">\n'
        f'  <img src="./assets/edge-rail-top.svg" alt="" width="62%" />\n'
        f'</div>\n\n'
        f'<div align="center">\n'
        f'  <img src="https://media.giphy.com/media/qgQUggAC3Pfv687qPC/giphy.gif" width="380" alt="Coding Bot" />\n'
        f'</div>\n\n'
        f'<div align="center">\n'
        f'  <img src="./assets/edge-rail-bottom.svg" alt="" width="62%" />\n'
        f'</div>'
    )


def _build_badges_block(event: dict, meta: dict, next_date: date, next_event: dict) -> str:
    p = event["palette"]
    np_ = next_event["palette"]
    prim = _hex(p["primary"])
    sec = _hex(np_["primary"])
    panel = _hex(p["bg_panel"])
    ev_msg = quote(event["short_name"], safe="")
    nxt_msg = quote(f"{next_event['short_name']} ({next_date.strftime('%b')} {next_date.day:02d})", safe="")
    return (
        f'<div align="center">\n'
        f'  <a href="https://github.com/{meta["github_username"]}">\n'
        f'    <img src="https://img.shields.io/github/followers/{meta["github_username"]}?label=Followers&style=for-the-badge&color={panel}&labelColor={prim}&logo=github&logoColor={panel}" alt="Followers" />\n'
        f'  </a>\n'
        f'  &nbsp;\n'
        f'  <img src="https://img.shields.io/badge/Theme-{ev_msg}-{prim}?style=for-the-badge&labelColor={panel}" alt="Active Seasonal Theme" />\n'
        f'  &nbsp;\n'
        f'  <img src="https://img.shields.io/badge/Next%20Switch-{nxt_msg}-{sec}?style=for-the-badge&labelColor={panel}" alt="Next Theme Switch" />\n'
        f'</div>'
    )


def _build_stats_block(event: dict, meta: dict) -> str:
    p = event["palette"]
    user = meta["github_username"]
    card_theme = event.get("summary_card_theme", "tokyonight")
    bg = _hex(p["bg_deep"])
    border = _hex(p["primary"])
    stroke = _hex(p["accent"])
    ring = _hex(p["primary"])
    fire = _hex(p["secondary"])
    curr_num = _hex(p["core"])
    side_nums = _hex(p["text_main"])
    label = _hex(p["text_muted"])
    dates = _hex(p["text_muted"])
    streak_url = (
        f"https://streak-stats.demolab.com/?user={user}&hide_border=false"
        f"&background={bg}&border={border}&stroke={stroke}&ring={ring}&fire={fire}"
        f"&currStreakNum={curr_num}&sideNums={side_nums}&currStreakLabel={border}"
        f"&sideLabels={label}&dates={dates}&border_radius=12"
    )
    return (
        f'<div align="center">\n'
        f'  <img src="https://github-profile-summary-cards.vercel.app/api/cards/stats?username={user}&theme={card_theme}" alt="{meta["profile_name"]}\'s GitHub Stats" />\n'
        f'  &nbsp;\n'
        f'  <img src="https://github-profile-summary-cards.vercel.app/api/cards/most-commit-language?username={user}&theme={card_theme}" alt="Top Languages" />\n'
        f'</div>\n\n'
        f'<br/>\n\n'
        f'<div align="center">\n'
        f'  <img src="{streak_url}" alt="GitHub Streak" />\n'
        f'</div>'
    )


def _build_footer_block(event: dict, meta: dict) -> str:
    return (
        f'<div align="center">\n'
        f'  <img src="./assets/footer-banner.svg" alt="{meta["profile_name"]} - {event["name"]} Footer" width="100%" />\n'
        f'</div>'
    )


def write_assets(
    config: dict,
    event: dict,
    active_span: tuple[date, date],
    next_date: date,
    next_event: dict,
    as_of: date,
) -> list[Path]:
    meta = config["meta"]
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "hero-banner.svg": render_hero_banner(event, meta, active_span),
        "status-strip.svg": render_status_strip(event, active_span, next_date, next_event, as_of),
        "edge-divider.svg": render_edge_divider(event),
        "edge-rail-top.svg": render_edge_rail(event, reverse=False),
        "edge-rail-bottom.svg": render_edge_rail(event, reverse=True),
        "section-about.svg": render_section_header(event, "01", "About Me", "Profile"),
        "section-stack.svg": render_section_header(event, "02", "Tech Stack", "Arsenal"),
        "section-projects.svg": render_section_header(event, "03", "Top Projects", "Showcase"),
        "section-stats.svg": render_section_header(event, "04", "GitHub Activity & Stats", "Telemetry"),
        "footer-banner.svg": render_footer_banner(event, meta),
    }
    written: list[Path] = []
    for filename, content in outputs.items():
        target = ASSETS_DIR / filename
        target.write_text(content, encoding="utf-8", newline="\n")
        written.append(target)
    return written


def update_readme(
    config: dict,
    event: dict,
    next_date: date,
    next_event: dict,
    readme_path: Path = README_PATH,
) -> None:
    raw = readme_path.read_bytes()
    eol = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    meta = config["meta"]

    text = _replace_marker_block(text, START_HERO, END_HERO, _build_hero_block(event, meta))
    text = _replace_marker_block(text, START_BADGES, END_BADGES, _build_badges_block(event, meta, next_date, next_event))
    text = _replace_marker_block(text, START_STATS, END_STATS, _build_stats_block(event, meta))
    text = _replace_marker_block(text, START_FOOTER, END_FOOTER, _build_footer_block(event, meta))

    readme_path.write_bytes(text.replace("\n", eol).encode("utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Update GitHub README seasonal lightning theme.")
    parser.add_argument("--date", help="Override target date (YYYY-MM-DD) in local timezone.")
    parser.add_argument("--event", help="Force a specific event id from config/seasonal_events.json.")
    parser.add_argument("--check", action="store_true", help="Print resolved theme without writing files.")
    args = parser.parse_args()

    config = load_config()
    as_of = date.fromisoformat(args.date) if args.date else local_today(config)

    if args.event:
        event = get_event_by_id(config, args.event)
        next_date, next_event = find_next_transition(config, as_of, current_event_id=event["id"])
        active_span = (as_of, as_of)
    else:
        event = resolve_event(config, as_of)
        active_span = active_span_for_date(config, as_of, event["id"])
        next_date, next_event = find_next_transition(config, as_of, current_event_id=event["id"])

    if args.check:
        print(
            f"date={as_of.isoformat()} active={event['id']} ({event['name']}) "
            f"span={active_span[0].isoformat()}..{active_span[1].isoformat()} "
            f"next={next_date.isoformat()}->{next_event['id']} ({next_event['name']})"
        )
        return 0

    written = write_assets(config, event, active_span, next_date, next_event, as_of)
    update_readme(config, event, next_date, next_event)
    print(
        f"Updated {len(written)} SVG assets and README.md for {event['name']} "
        f"(active {active_span[0]}..{active_span[1]}; next: {next_event['name']} on {next_date})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
