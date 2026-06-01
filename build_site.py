#!/usr/bin/env python3
"""build_site.py — Cameron Graham portfolio site builder."""

import re, sys, yaml
from pathlib import Path

YAML_PATH = Path("entries.yaml")
HTML_PATH = Path("index.html")

TYPE_ORDER = ["concert-music","electronic-music","performance","installation",
              "moving-image","intermedia","writing","research"]
TYPE_LABELS = {"concert-music":"concert music","electronic-music":"electronic music",
               "performance":"performance","installation":"installation",
               "moving-image":"moving image","intermedia":"intermedia",
               "writing":"writing","research":"research"}

def load_yaml():
    with open(YAML_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)

def extract_year(entry):
    s = str(entry.get("sort",""))
    try: return int(s[:4])
    except: return None

def strip_year_from_date(date_str, year):
    """Remove the year from a display date string, clean up leftovers."""
    if not year or not date_str:
        return date_str
    s = re.sub(rf"\b{year}\b", "", str(date_str))
    s = re.sub(r"[-–/,\s]+$", "", s)   # trailing punctuation
    s = re.sub(r"^[-–/,\s]+", "", s)   # leading punctuation
    s = s.strip()
    return s

def render_type_filters(data):
    in_use = {t for e in data.get("entries",[]) if e.get("visible",True)
              for t in e.get("types",[])}
    ordered = [t for t in TYPE_ORDER if t in in_use]
    ordered += sorted(in_use - set(TYPE_ORDER))
    btns = ['<button data-type-filter="all" class="active">all</button>']
    for t in ordered:
        btns.append(f'<button data-type-filter="{t}">{TYPE_LABELS.get(t, t.replace("-"," "))}</button>')
    return "\n".join(btns)

def render_theme_filters(data):
    themes = data.get("themes",[])
    if not themes: return ""
    btns = ['<button data-theme-filter="all" class="active">all</button>']
    for th in themes:
        btns.append(f'<button data-theme-filter="{th["slug"]}">{th["label"]}</button>')
    return "\n".join(btns)

def render_year_filters(data):
    years = {extract_year(e) for e in data.get("entries",[]) if e.get("visible",True)}
    years = sorted([y for y in years if y], reverse=True)
    if not years: return ""
    btns = ['<button data-year-filter="all" class="active">all years</button>']
    for y in years:
        btns.append(f'<button data-year-filter="{y}">{y}</button>')
    return "\n".join(btns)

def render_timeline(data):
    entries = [e for e in data.get("entries",[]) if e.get("visible",True)]
    entries.sort(key=lambda e: str(e.get("sort","")), reverse=True)

    items = []
    current_year = None

    for e in entries:
        year = extract_year(e)

        if year and year != current_year:
            items.append(f'<li class="year-heading" data-year="{year}">{year}</li>')
            current_year = year

        types_list  = e.get("types", [])
        themes_list = e.get("themes", [])
        type_str    = " ".join(types_list)
        theme_str   = " ".join(themes_list)
        first_type  = types_list[0] if types_list else ""
        first_label = TYPE_LABELS.get(first_type, first_type.replace("-"," "))
        desc        = e.get("description_html","")
        year_attr   = f' data-year="{year}"' if year else ""

        # Strip year from date display — it's already shown in the year heading
        date_display = strip_year_from_date(e.get("date",""), year)

        items.append(
            f'<li class="entry-row" data-type="{type_str}" data-themes="{theme_str}"{year_attr}>'
            f'<span class="entry-date">{date_display}</span>'
            f'<span class="entry-type">{first_label}</span>'
            f'<span class="entry-desc">{desc}</span>'
            f'</li>'
        )
    return "\n".join(items)

def replace_block(html, tag, content):
    pattern = re.compile(
        rf"<!-- {re.escape(tag)}_START -->.*?<!-- {re.escape(tag)}_END -->",
        re.DOTALL
    )
    replacement = f"<!-- {tag}_START -->{content}<!-- {tag}_END -->"
    result, n = pattern.subn(replacement, html)
    if n == 0: print(f"  WARNING: marker {tag} not found")
    return result

def render_module(tag, content_html):
    return f"<!-- {tag}_START -->{content_html}<!-- {tag}_END -->"

def build():
    if not YAML_PATH.exists(): print(f"ERROR: {YAML_PATH} not found"); sys.exit(1)
    if not HTML_PATH.exists(): print(f"ERROR: {HTML_PATH} not found"); sys.exit(1)

    data = load_yaml()
    html = HTML_PATH.read_text(encoding="utf-8")
    original = html

    html = replace_block(html, "TYPE_FILTERS",  render_type_filters(data))
    html = replace_block(html, "THEME_FILTERS", render_theme_filters(data))
    html = replace_block(html, "YEAR_FILTERS",  render_year_filters(data))
    html = replace_block(html, "TIMELINE",      render_timeline(data))

    site = data.get("site",{})
    show = site.get("show",{})

    def mod(tag, content): return replace_block(html, tag, render_module(tag, content))

    # Heading
    if show.get("heading", True) and site.get("heading_html"):
        html = replace_block(html, "HEADING", render_module("HEADING", f'<h2 id="header">{site["heading_html"]}</h2>'))
    else:
        html = replace_block(html, "HEADING", render_module("HEADING", ""))

    # News
    items = site.get("news",[])
    if show.get("news", True) and items:
        lis = "".join(f"<li>{n}</li>" for n in items)
        html = replace_block(html, "NEWS", render_module("NEWS", f'<h2>News</h2><ul id="news">{lis}</ul>'))
    else:
        html = replace_block(html, "NEWS", render_module("NEWS", ""))

    # Bio
    bio = site.get("bio_html","")
    if show.get("bio", True) and bio:
        html = replace_block(html, "BIO", render_module("BIO", f'<h2>Bio</h2><p id="bio">{bio}</p>'))
    else:
        html = replace_block(html, "BIO", render_module("BIO", ""))

    # Affiliations
    items = site.get("affiliations",[])
    if show.get("affiliations", True) and items:
        lis = "".join(f"<li>{n}</li>" for n in items)
        html = replace_block(html, "AFFILIATIONS", render_module("AFFILIATIONS", f'<h2>Affiliations</h2><ul id="affiliations">{lis}</ul>'))
    else:
        html = replace_block(html, "AFFILIATIONS", render_module("AFFILIATIONS", ""))

    # Links
    items = site.get("links",[])
    if show.get("links", True) and items:
        lis = "".join(f"<li>{n}</li>" for n in items)
        html = replace_block(html, "LINKS", render_module("LINKS", f'<h2>Links</h2><ul id="links">{lis}</ul>'))
    else:
        html = replace_block(html, "LINKS", render_module("LINKS", ""))

    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"Built {HTML_PATH} — {'changes written' if html != original else 'no changes'}")

if __name__ == "__main__":
    if "--check" in sys.argv:
        d = load_yaml(); print(f"YAML valid — {len(d.get('entries',[]))} entries")
    else:
        build()
