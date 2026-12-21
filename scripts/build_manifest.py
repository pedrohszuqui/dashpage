#!/usr/bin/env python3
"""Scans root HTML dashboards in dashpage and builds dashboards.json + assets/dashboards-data.js.

Zero external dependencies (Python stdlib only). Run locally whenever dashboard
HTML files are added or updated before pushing to GitHub Pages.
"""

from __future__ import annotations

import html
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IGNORE_FILES = {"index.html", "404.html"}

HEAD_START = "<!-- dashpage-head:start -->"
HEAD_END = "<!-- dashpage-head:end -->"
BODY_START = "<!-- dashpage-body:start -->"
BODY_END = "<!-- dashpage-body:end -->"

DASHPAGE_HEAD_SNIPPET = f"""{HEAD_START}
<meta name="color-scheme" content="light dark">
<script>try{{var s=localStorage.getItem("color-scheme");if(s==="light"||s==="dark"){{document.querySelector('meta[name="color-scheme"]').content=s;}}}}catch(_){{}}</script>
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">
<link rel="apple-touch-icon" sizes="180x180" href="assets/apple-touch-icon.png">
<link rel="stylesheet" href="assets/dashboard-theme.css">
{HEAD_END}"""

DASHPAGE_BODY_SNIPPET = f"""{BODY_START}
<script src="assets/dashboards-data.js" defer></script>
<script src="assets/dashboard-shell.js" defer></script>
{BODY_END}"""

# Known Ramires Viveiro dashboard catalog rules (matched against lowercase filename).
# Any new/unknown .html dashboard added later automatically gets sensible defaults.
KNOWN_RULES = [
    {
        "match": ("painel-gerencial", "painel_gerencial"),
        "title": "Painel Gerencial",
        "subtitle": "Visão consolidada operacional do viveiro: inventário, produção, casa de sombra, CVs e expedição.",
        "category": "Gestão",
        "accent": "green",
        "icon": "layers",
        "order": 1,
        "featured": True,
    },
    {
        "match": ("painel-consolidado", "painel_consolidado"),
        "title": "Painel Consolidado",
        "subtitle": "Panorama completo do viveiro integrando todas as frentes operacionais e indicadores financeiros.",
        "category": "Gestão",
        "accent": "green",
        "icon": "layers",
        "order": 2,
        "featured": False,
    },
    {
        "match": ("executiv", "acompanhamento-geral", "acompanhamento_geral"),
        "title": "Dashboard Executivo",
        "subtitle": "Resumo gerencial consolidado para acompanhamento rápido de metas e resultados do mês.",
        "category": "Gestão",
        "accent": "green",
        "icon": "compass",
        "order": 3,
        "featured": False,
    },
    {
        "match": ("inventario", "inventário", "acs"),
        "title": "Inventário de Mudas",
        "subtitle": "Estoque atual nas Áreas de Crescimento (ACs), Casa de Sombra e CVs, com perda prevista e quebra por clone.",
        "category": "Estoque & Estrutura",
        "accent": "green",
        "icon": "trees",
        "order": 10,
        "featured": False,
    },
    {
        "match": ("mapa",),
        "title": "Mapa Aéreo do Viveiro",
        "subtitle": "Visão espacial (bird's-eye view) das áreas físicas do viveiro cruzada com o inventário atual.",
        "category": "Estoque & Estrutura",
        "accent": "teal",
        "icon": "map",
        "order": 15,
        "featured": False,
    },
    {
        "match": ("producao", "produção", "prod"),
        "title": "Produção de Estacas",
        "subtitle": "Coleta diária de estacas e bandejas por colaboradora, ritmo frente à meta de 32 bandejas/dia e ranking.",
        "category": "Produção",
        "accent": "blue",
        "icon": "sprout",
        "order": 20,
        "featured": False,
    },
    {
        "match": ("qualidade", "cqe", "estaqueamento"),
        "title": "Qualidade do Estaqueamento (CQE)",
        "subtitle": "Checagens diárias nos 5 critérios de qualidade (profundidade, inclinação, centralização, tamanho e padrão).",
        "category": "Qualidade",
        "accent": "amber",
        "icon": "shield",
        "order": 30,
        "featured": False,
    },
    {
        "match": ("sombra_selecao", "sombra-selecao", "selecao", "seleção"),
        "title": "Casa de Sombra — 1ª Seleção",
        "subtitle": "Acompanhamento diário de mudas selecionadas vs. descarte e índice de aproveitamento na 1ª seleção.",
        "category": "Casa de Sombra",
        "accent": "terra",
        "icon": "filter",
        "order": 40,
        "featured": False,
    },
    {
        "match": ("sombra_media", "sombra-media", "media_cs", "media-cs"),
        "title": "Casa de Sombra — Média de Seleção",
        "subtitle": "Média diária de mudas selecionadas por colaboradora frente à meta única de 8.000 mudas/dia.",
        "category": "Casa de Sombra",
        "accent": "green",
        "icon": "award",
        "order": 45,
        "featured": False,
    },
    {
        "match": ("_cv", "-cv", "cvs", "vegetacao", "vegetação"),
        "title": "Casas de Vegetação (CVs)",
        "subtitle": "Evolução de temperatura (inicial, máxima, final) e lâmina de irrigação por barra com alertas térmicos.",
        "category": "Estoque & Estrutura",
        "accent": "teal",
        "icon": "thermometer",
        "order": 50,
        "featured": False,
    },
    {
        "match": ("venda", "expedicao", "expedição"),
        "title": "Vendas & Expedições",
        "subtitle": "Programação de saídas, volumes por cliente, próximas expedições e previsão de recebimentos.",
        "category": "Gestão",
        "accent": "amber",
        "icon": "truck",
        "order": 60,
        "featured": False,
    },
]

MONTH_NAMES_PT = (
    "janeiro",
    "fevereiro",
    "março",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def clean_text(raw: str) -> str:
    txt = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", txt).strip()


def normalize_month_label(raw: str) -> str:
    s = re.sub(r"\s*[-·/]\s*", "/", raw.strip())
    s = re.sub(r"\s+", " ", s)
    parts = re.split(r"[\s/]+", s)
    if len(parts) == 2 and parts[1].isdigit():
        m = parts[0].lower()
        if m == "marco":
            m = "março"
        return f"{m.capitalize()}/{parts[1]}"
    return raw.strip()


def extract_html_metadata(file_path: Path) -> dict[str, str]:
    text = file_path.read_text(encoding="utf-8", errors="ignore")

    title_match = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
    raw_title = clean_text(title_match.group(1)) if title_match else file_path.stem.replace("_", " ").replace("-", " ").title()

    sub_match = re.search(r'<p[^>]*class="[^"]*\b(?:sub|subtitle|lead)\b[^"]*"[^>]*>(.*?)</p>', text, re.IGNORECASE | re.DOTALL)
    raw_sub = clean_text(sub_match.group(1)) if sub_match else ""

    gerado_match = re.search(r'"gerado"\s*:\s*"([^"]+)"', text)
    gerado = gerado_match.group(1).strip() if gerado_match else ""

    # Try to detect reference period from title first, then embedded JSON mes/periodo fields
    period = ""
    month_pattern = r"\b(?:" + "|".join(MONTH_NAMES_PT) + r")(?:\s*[-/·]\s*|\s+)20\d{2}\b"

    title_month = re.search(month_pattern, raw_title, re.IGNORECASE)
    if title_month:
        period = normalize_month_label(title_month.group(0))
    else:
        mes_field = re.search(r'"(?:mes_atual|mes|periodo|referencia)"\s*:\s*"([^"]+)"', text)
        if mes_field:
            cand = mes_field.group(1).strip()
            m_cand = re.search(month_pattern, cand, re.IGNORECASE)
            if m_cand:
                period = normalize_month_label(m_cand.group(0))
        if not period:
            all_months = re.findall(month_pattern, text[:120000], re.IGNORECASE)
            if all_months:
                # Pick the last chronologically/listed month if multiple monthly tabs exist
                uniq = list(dict.fromkeys(normalize_month_label(m) for m in all_months))
                period = uniq[0] if len(uniq) == 1 else f"{uniq[0]} – {uniq[-1]}" if len(uniq) > 2 else uniq[-1]
        if not period:
            year_match = re.search(r"\b20\d{2}\b", raw_title)
            if year_match:
                period = year_match.group(0)

    return {
        "raw_title": raw_title,
        "raw_subtitle": raw_sub,
        "gerado": gerado,
        "period": period,
    }


def match_rule(filename: str) -> dict | None:
    low = filename.lower()
    for rule in KNOWN_RULES:
        if any(token in low for token in rule["match"]):
            return rule
    return None


def harmonize_dashboard_html(path: Path) -> bool:
    """Idempotently aligns a dashboard HTML file with Dashpage theme, dark mode, mobile & PWA shell.

    Preserves the file's original mtime so dashboard update timestamps reflect data updates.
    Returns True if the file was modified.
    """
    stat = path.stat()
    original = path.read_text(encoding="utf-8", errors="ignore")
    updated = original

    # Ensure viewport-fit=cover for mobile notches/safe-areas
    vp_re = re.compile(r'<meta\s+name=["\']viewport["\'][^>]*>', re.IGNORECASE)
    vp_tag = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
    if vp_re.search(updated):
        updated = vp_re.sub(vp_tag, updated, count=1)

    # Inject or refresh head snippet right before </head> (after inline <style> so cascade overrides cleanly)
    head_block_re = re.compile(re.escape(HEAD_START) + r".*?" + re.escape(HEAD_END), re.DOTALL)
    if head_block_re.search(updated):
        updated = head_block_re.sub(lambda _: DASHPAGE_HEAD_SNIPPET, updated, count=1)
    else:
        updated = re.sub(r"</head>", lambda _: f"\n{DASHPAGE_HEAD_SNIPPET}\n</head>", updated, count=1, flags=re.IGNORECASE)

    # Inject or refresh body snippet right before </body>
    body_block_re = re.compile(re.escape(BODY_START) + r".*?" + re.escape(BODY_END), re.DOTALL)
    if body_block_re.search(updated):
        updated = body_block_re.sub(lambda _: DASHPAGE_BODY_SNIPPET, updated, count=1)
    else:
        updated = re.sub(r"</body>", lambda _: f"\n{DASHPAGE_BODY_SNIPPET}\n</body>", updated, count=1, flags=re.IGNORECASE)

    if updated != original:
        path.write_text(updated, encoding="utf-8")
        os.utime(path, (stat.st_atime, stat.st_mtime))
        return True
    return False


def build_manifest() -> dict:
    html_files = sorted(
        [
            p
            for p in ROOT.iterdir()
            if p.is_file() and p.suffix.lower() == ".html" and p.name.lower() not in IGNORE_FILES
        ],
        key=lambda p: p.name.lower(),
    )

    styled_count = 0
    for path in html_files:
        if harmonize_dashboard_html(path):
            styled_count += 1
    if styled_count:
        print(f"Aligned {styled_count} dashboard(s) with Dashpage theme & dark mode.")

    items = []
    for path in html_files:
        stat = path.stat()
        mtime = datetime.fromtimestamp(stat.st_mtime)
        meta = extract_html_metadata(path)
        rule = match_rule(path.name)

        title = rule["title"] if rule else meta["raw_title"]
        subtitle = rule["subtitle"] if rule else (meta["raw_subtitle"] or f"Dashboard interativo · {path.name}")
        category = rule["category"] if rule else "Operacional"
        accent = rule["accent"] if rule else "green"
        icon = rule["icon"] if rule else "chart"
        order = rule["order"] if rule else 100
        featured = bool(rule["featured"]) if rule else False

        items.append(
            {
                "id": re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-"),
                "file": path.name,
                "title": title,
                "htmlTitle": meta["raw_title"],
                "subtitle": subtitle,
                "category": category,
                "accent": accent,
                "icon": icon,
                "period": meta["period"] or mtime.strftime("%m/%Y"),
                "generatedAt": meta["gerado"] or mtime.strftime("%d/%m/%Y %H:%M"),
                "updatedIso": mtime.isoformat(timespec="seconds"),
                "updatedLabel": mtime.strftime("%d/%m/%Y %H:%M"),
                "sizeBytes": stat.st_size,
                "sizeKb": round(stat.st_size / 1024),
                "featured": featured,
                "order": order,
            }
        )

    items.sort(key=lambda item: (item["order"], item["title"].lower()))

    # If none marked featured, promote the first item
    if items and not any(i["featured"] for i in items):
        items[0]["featured"] = True

    if items:
        latest_mtime = max(datetime.fromisoformat(i["updatedIso"]) for i in items)
    else:
        latest_mtime = datetime.now()
    categories = []
    for item in items:
        if item["category"] not in categories:
            categories.append(item["category"])

    manifest = {
        "brand": "Viveiro Ramires",
        "portal": "Dashpage · Central de Dashboards",
        "generatedIso": latest_mtime.isoformat(timespec="seconds"),
        "generatedLabel": latest_mtime.strftime("%d/%m/%Y %H:%M"),
        "totalDashboards": len(items),
        "categories": categories,
        "dashboards": items,
    }
    return manifest


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except Exception:
                pass

    manifest = build_manifest()

    json_path = ROOT / "dashboards.json"
    json_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    json_path.write_text(json_text, encoding="utf-8")

    assets_dir = ROOT / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    js_path = assets_dir / "dashboards-data.js"
    js_path.write_text(
        "// Auto-generated by scripts/build_manifest.py — do not edit manually.\n"
        f"window.DASHBOARDS_DATA = {json.dumps(manifest, ensure_ascii=False, indent=2)};\n",
        encoding="utf-8",
    )

    print(f"Manifest generated: {manifest['totalDashboards']} dashboards -> {json_path.name} & assets/{js_path.name}")
    for d in manifest["dashboards"]:
        star = "*" if d["featured"] else " "
        print(f"  [{star}] {d['file']} -> {d['title']} ({d['category']} | {d['period']} | {d['sizeKb']} KB)")


if __name__ == "__main__":
    main()
