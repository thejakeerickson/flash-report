#!/usr/bin/env python3
"""
render.py for Flash Report

Reads a JSON data file, renders the Jinja HTML template, and converts it to PDF
via headless Chrome.

Usage:
  python src/render.py                              # uses src/sample_data.json
  python src/render.py --data path/to/your.json
  python src/render.py --data your.json --out out.pdf

The point of this starter: separate DATA from PRESENTATION. You bring the data
(from your POS, project tracker, accounting system, paste-in spreadsheet,
whatever). The template + this script do the rest.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

SCRIPT_DIR = Path(__file__).parent
REPO_DIR = SCRIPT_DIR.parent
TEMPLATE_DIR = REPO_DIR / "templates"
DEFAULT_DATA = SCRIPT_DIR / "sample_data.json"
DEFAULT_OUT = REPO_DIR / "examples" / "sample_flash.pdf"


# ---------------------------------------------------------------------------
# Chrome discovery
# ---------------------------------------------------------------------------
def resolve_chrome() -> str:
    """Find a usable Chrome/Chromium binary. Override with CHROME_BINARY env var."""
    env = os.environ.get("CHROME_BINARY")
    if env and Path(env).exists():
        return env
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return "google-chrome"


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def fmt_money(v, decimals=0):
    if v is None:
        return "0"
    if decimals:
        return f"{v:,.{decimals}f}"
    return f"{v:,.0f}"


def fmt_pct(v_pct, decimals=1):
    """v_pct is a percentage value already (e.g. 11.6, not 0.116)."""
    return f"{v_pct:.{decimals}f}%"


def arrow_of(pct):
    if pct is None:
        return ""
    return "▲" if pct >= 0 else "▼"


def class_of(pct):
    if pct is None:
        return "flat"
    return "up" if pct >= 0 else "down"


def severity_of(value_pct, yellow_at, red_at):
    if value_pct >= red_at:
        return "red"
    if value_pct >= yellow_at:
        return "yellow"
    return "green"


# ---------------------------------------------------------------------------
# Core: turn raw data into template context
# ---------------------------------------------------------------------------
def build_context(data: dict) -> dict:
    """Transform sample_data.json shape into the variables daily_flash.html expects.

    This is where the analytical layer lives:
      - YoY pct vs same-day-of-week last year (hero + MTD)
      - Run-rate projection for month-end
      - Severity coloring for variance indicators

    If you adapt this for a different business, this is the function you edit.
    """
    target_date = date.fromisoformat(data["date_iso"])

    # ---------------- Hero ----------------
    hero_in = data["hero"]
    today_val = hero_in["value_yesterday"]
    ly_val = hero_in.get("value_same_dow_last_year")
    yoy_pct = None
    if ly_val and ly_val > 0:
        yoy_pct = (today_val - ly_val) / ly_val * 100

    hero = {
        "eyebrow": hero_in["eyebrow"],
        "value_fmt": fmt_money(today_val),
        "submeta": hero_in.get("submeta", ""),
        "yoy_pct": yoy_pct,
        "yoy_pct_fmt": fmt_pct(abs(yoy_pct)) if yoy_pct is not None else "",
        "yoy_class": class_of(yoy_pct),
        "yoy_arrow": arrow_of(yoy_pct),
        "ly_label": hero_in.get("ly_label", ""),
        "ly_value_fmt": fmt_money(ly_val) if ly_val else "0",
    }

    # ---------------- Segments ----------------
    segments = [
        {
            "name": s["name"],
            "value_fmt": fmt_money(s["value"], 2),
            "meta_a": s.get("meta_a", ""),
            "meta_b": s.get("meta_b", ""),
        }
        for s in data["segments"]
    ]

    # ---------------- MTD + projection ----------------
    mtd_in = data["mtd"]
    mtd_val = mtd_in["value"]
    mtd_ly = mtd_in.get("value_same_days_last_year")
    mtd_yoy_pct = None
    if mtd_ly and mtd_ly > 0:
        mtd_yoy_pct = (mtd_val - mtd_ly) / mtd_ly * 100

    mtd = {
        "label": mtd_in.get("label", "Net sales"),
        "value_fmt": fmt_money(mtd_val),
        "yoy_pct_fmt": fmt_pct(abs(mtd_yoy_pct)) if mtd_yoy_pct is not None else "",
        "yoy_class": class_of(mtd_yoy_pct),
        "yoy_arrow": arrow_of(mtd_yoy_pct),
    }

    # Run-rate projection: MTD * (days_in_month / days_elapsed)
    proj_in = data["projection"]
    next_month = (target_date.replace(day=28) + timedelta(days=4)).replace(day=1)
    days_in_month = (next_month - timedelta(days=1)).day
    days_elapsed = target_date.day
    projected = mtd_val * (days_in_month / days_elapsed) if days_elapsed else 0

    last_mo_total = proj_in.get("last_mo_total")
    ly_full_mo_total = proj_in.get("ly_full_mo_total")

    proj_lm_pct = ((projected - last_mo_total) / last_mo_total * 100) if last_mo_total else None
    proj_ly_pct = ((projected - ly_full_mo_total) / ly_full_mo_total * 100) if ly_full_mo_total else None

    ly_target = target_date.replace(year=target_date.year - 1)
    projection = {
        "value_fmt": fmt_money(projected),
        "last_mo_total_fmt": fmt_money(last_mo_total) if last_mo_total else "0",
        "lm_pct_fmt": fmt_pct(abs(proj_lm_pct)) if proj_lm_pct is not None else "",
        "lm_class": class_of(proj_lm_pct),
        "lm_arrow": arrow_of(proj_lm_pct),
        "ly_full_mo_total_fmt": fmt_money(ly_full_mo_total) if ly_full_mo_total else "0",
        "ly_pct_fmt": fmt_pct(abs(proj_ly_pct)) if proj_ly_pct is not None else "",
        "ly_class": class_of(proj_ly_pct),
        "ly_arrow": arrow_of(proj_ly_pct),
        "ly_mo_caps": ly_target.strftime("%b %Y"),
    }

    # ---------------- Variance Indicators ----------------
    variance_indicators = []
    for ind in data["variance_indicators"]:
        if "fixed_severity" in ind:
            severity = ind["fixed_severity"]
            value = ind.get("mtd_value_text", "")
            yesterday = ind.get("yesterday_value_text", "")
        else:
            v = ind["mtd_value_pct"]
            severity = severity_of(v, ind["yellow_at"], ind["red_at"])
            value = fmt_pct(v)
            ydy = ind.get("yesterday_value_pct")
            yesterday = f"yesterday {fmt_pct(ydy)}" if ydy is not None else ""

        variance_indicators.append({
            "label": ind["label"],
            "value": value,
            "target": ind["target_text"],
            "yesterday": yesterday,
            "severity": severity,
        })

    # ---------------- Page 2 ----------------
    page_2 = None
    if data.get("page_2"):
        p2 = data["page_2"]
        last_7 = None
        if p2.get("last_7"):
            days = p2["last_7"]["days"]
            max_v = max((d["value"] for d in days), default=1) or 1
            last_7 = {
                "label": p2["last_7"].get("label", "Total"),
                "days": [
                    {
                        "label": d["label"],
                        "value_fmt": fmt_money(d["value"]),
                        "height_pct": max(8, int((d["value"] / max_v) * 100)),
                    }
                    for d in days
                ],
            }
        page_2 = {
            "title": p2.get("title", ""),
            "composition": p2.get("composition"),
            "last_7": last_7,
        }

    # ---------------- Assemble ----------------
    return {
        "company_name": data["company_name"],
        "subtitle": data.get("subtitle", ""),
        "date_iso": target_date.isoformat(),
        "date_long": target_date.strftime("%A, %B %-d, %Y"),
        "mo_caps": target_date.strftime("%B %Y").upper(),
        "generated_at": datetime.now().strftime("%b %-d, %Y · %-I:%M %p"),
        "footer_text": data.get("footer_text", "Daily Flash"),
        "hero": hero,
        "segments_label": data.get("segments_label", "By Segment"),
        "segments": segments,
        "mtd": mtd,
        "projection": projection,
        "variance_indicators": variance_indicators,
        "page_2": page_2,
    }


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------
def render_html(ctx: dict) -> str:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    return env.get_template("daily_flash.html").render(**ctx)


def html_to_pdf(html: str, output_path: Path):
    chrome = resolve_chrome()
    if not Path(chrome).exists():
        print(f"ERROR: Chrome not found. Set CHROME_BINARY or install Chrome.")
        print(f"  Tried: {chrome}")
        sys.exit(1)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
        html_path = f.name

    try:
        result = subprocess.run(
            [
                chrome,
                "--headless=new",
                "--no-sandbox",
                "--disable-gpu",
                "--no-pdf-header-footer",
                "--virtual-time-budget=8000",
                f"--print-to-pdf={output_path}",
                f"file://{html_path}",
            ],
            capture_output=True,
            timeout=60,
        )
        if result.returncode != 0:
            print(f"ERROR: Chrome failed (code {result.returncode})")
            print(f"  stderr: {result.stderr.decode(errors='ignore')[:500]}")
            sys.exit(1)
    finally:
        try:
            os.unlink(html_path)
        except OSError:
            pass

    if not output_path.exists():
        print(f"ERROR: PDF not created at {output_path}")
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="Render a Daily Flash PDF from JSON data.")
    ap.add_argument("--data", default=str(DEFAULT_DATA), help="Path to JSON data file.")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="Output PDF path.")
    ap.add_argument("--keep-html", action="store_true", help="Save rendered HTML next to the PDF.")
    args = ap.parse_args()

    data_path = Path(args.data)
    if not data_path.exists():
        print(f"ERROR: Data file not found: {data_path}")
        sys.exit(1)

    with open(data_path) as f:
        data = json.load(f)

    ctx = build_context(data)
    html = render_html(ctx)

    out_path = Path(args.out)
    if args.keep_html:
        html_path = out_path.with_suffix(".html")
        html_path.write_text(html, encoding="utf-8")
        print(f"HTML saved: {html_path}")

    html_to_pdf(html, out_path)
    print(f"PDF rendered: {out_path}")


if __name__ == "__main__":
    main()
