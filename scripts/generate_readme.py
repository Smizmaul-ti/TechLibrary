#!/usr/bin/env python3
"""Gera README.md e os SVGs dinâmicos a partir de catalog/books.json e catalog/distribution.json.

Uso:
  python3 scripts/generate_readme.py            # escreve README.md e SVGs de métricas/navegação
  python3 scripts/generate_readme.py --check    # falha se README.md diferir da saída gerada
  python3 scripts/generate_readme.py --stdout   # imprime README.md sem gravar
Somente biblioteca padrão. A saída é determinística (sem datas).
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "books.json"
DISTRIBUTION = ROOT / "catalog" / "distribution.json"
BRANDING = ROOT / "assets" / "branding"
README = ROOT / "README.md"

CATEGORY_ICONS = {
    "Engenharia e Arquitetura de Software": "icon-cat-engenharia.svg",
    "Algoritmos e Fundamentos": "icon-cat-algoritmos.svg",
    "Web, Mobile e APIs": "icon-cat-web.svg",
    "DevOps e Cloud": "icon-cat-devops.svg",
    "Dados, BI e Estatística": "icon-cat-dados.svg",
    "Agilidade e Qualidade": "icon-cat-agilidade.svg",
    "Carreira, Produto e Soft Skills": "icon-cat-carreira.svg",
    "Liderança e Cultura": "icon-cat-lideranca.svg",
}

LANGUAGES = {"pt-BR": "Português", "en": "Inglês"}
ROLES = {"editor": "Organização", "translator": "Tradução"}
HEADER_ALT = (
    "Tech Library — Livros e referências em tecnologia. Curadoria de livros e referências "
    "técnicas para estudo, consulta e evolução profissional em tecnologia."
)

METRICS_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 559 36" width="559" height="36" role="img" aria-label="{aria}">
  <g font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <!-- Grupo 1: Biblioteca (3 livros verticais, 24x24, y=6..30) -->
    <g transform="translate(4 0)">
      <g fill="none" stroke="{accent}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <rect x="1.2" y="10.9" width="5.6" height="18.2" rx="1.4"/>
        <rect x="9.2" y="6.9" width="5.6" height="22.2" rx="1.4"/>
        <rect x="17.2" y="8.9" width="5.6" height="20.2" rx="1.4"/>
      </g>
      <text x="35" y="25" font-size="20" fill="{text}"><tspan font-weight="700" fill="{strong}">{books_count}</tspan> <tspan font-weight="400" fill="{muted}">Livros</tspan></text>
    </g>

    <line x1="153" y1="6" x2="153" y2="30" stroke="{sep}" stroke-width="1"/>

    <!-- Grupo 2: Categorias (24x24, y=6..30) -->
    <g transform="translate(177 0)">
      <g fill="none" stroke="{accent}" stroke-width="1.8" stroke-linejoin="round">
        <rect x="1.9" y="6.9" width="9.2" height="9.2" rx="2"/>
        <rect x="14.9" y="6.9" width="9.2" height="9.2" rx="2"/>
        <rect x="1.9" y="19.9" width="9.2" height="9.2" rx="2"/>
        <rect x="14.9" y="19.9" width="9.2" height="9.2" rx="2"/>
      </g>
      <text x="36" y="25" font-size="20" fill="{text}"><tspan font-weight="700" fill="{strong}">{cats_count}</tspan> <tspan font-weight="400" fill="{muted}">Áreas do conhecimento</tspan></text>
    </g>

    <line x1="454" y1="6" x2="454" y2="30" stroke="{sep}" stroke-width="1"/>

    <!-- Grupo 3: Idiomas (BR · US, sem globo) -->
    <g transform="translate(478 0)">
      <g transform="translate(0 9.6) scale(1.2)">
        <rect width="20" height="14" rx="2" fill="#009B3A"/>
        <polygon points="10,2 18,7 10,12 2,7" fill="#FFDF00"/>
        <circle cx="10" cy="7" r="3" fill="#002776"/>
      </g>
      <circle cx="38" cy="18" r="2.0" fill="{muted}"/>
      <g transform="translate(52 9.6) scale(1.2)">
        <clipPath id="usFlag"><rect width="20" height="14" rx="2"/></clipPath>
        <g clip-path="url(#usFlag)">
          <rect width="20" height="14" fill="#FFFFFF"/>
          <rect y="0" width="20" height="2" fill="#B22234"/>
          <rect y="4" width="20" height="2" fill="#B22234"/>
          <rect y="8" width="20" height="2" fill="#B22234"/>
          <rect y="12" width="20" height="2" fill="#B22234"/>
          <rect width="9" height="8" fill="#3C3B6E"/>
          <circle cx="2.5" cy="2.5" r="0.6" fill="#FFFFFF"/>
          <circle cx="5.5" cy="2.5" r="0.6" fill="#FFFFFF"/>
          <circle cx="4" cy="4.2" r="0.6" fill="#FFFFFF"/>
          <circle cx="2.5" cy="5.8" r="0.6" fill="#FFFFFF"/>
          <circle cx="5.5" cy="5.8" r="0.6" fill="#FFFFFF"/>
        </g>
      </g>
    </g>
  </g>
</svg>
"""

def slug(text: str) -> str:
    """Âncora de título no GitHub: remove HTML, minúsculas, sem pontuação, espaços viram hífens."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[^\w\- ]", "", text.strip().lower())
    return text.replace(" ", "-")


def href(path: str) -> str:
    return "/".join(quote(part) for part in path.split("/"))


def credits(book: dict) -> str:
    parts = []
    authors = book["authors"]
    if authors:
        parts.append(f"<b>Autor:</b> {escape(authors[0])}")
        if len(authors) > 1:
            parts.append(f"<b>Coautores:</b> {escape(', '.join(authors[1:]))}")
    for item in book.get("contributors", []):
        parts.append(f"<b>{ROLES.get(item['role'], item['role'].title())}:</b> {escape(item['name'])}")
    return " · ".join(parts) if parts else "<b>Autoria:</b> não identificada"


def link_set(book: dict, dist: dict) -> str:
    pdf = href(book["files"]["pdf"])
    read = dist["links"]["readOnline"].replace("{pdf}", pdf)
    down = dist["links"]["download"].replace("{pdf}", pdf)
    items = [f'<a href="{read}">Ler online</a>', f'<a href="{down}">Download</a>']
    if book.get("official_url"):
        items.append(f'<a href="{escape(book["official_url"], quote=True)}">Edição oficial</a>')
    return " · ".join(items)


def book_block(book: dict, dist: dict) -> str:
    pdf = href(book["files"]["pdf"])
    cover = href(book["files"]["cover"])
    title = escape(book["title"])
    lang = LANGUAGES[book["language"]]
    return "\n".join([
        "<p>",
        f'<a href="{pdf}"><img align="left" src="{cover}" width="82" alt="Capa de {title}"></a>',
        f'<b><a href="{pdf}">{title}</a></b><br>',
        f"{credits(book)}<br>",
        f"{escape(book['description'])}<br>",
        f"<sub><b>Idioma:</b> {lang} · {link_set(book, dist)}</sub>",
        "</p>",
        '<br clear="left">',
    ])


def category_link(category: str) -> str:
    return f'<a href="#{slug(category)}">{escape(category)}</a>'


def write_dynamic_svgs(books_count: int, categories: list[str]) -> None:
    aria = f"{books_count} Livros · {len(categories)} Áreas do conhecimento · Idiomas: Português (Brasil) e Inglês"
    metrics_themes = {
        "light": dict(accent="#329B83", strong="#14252E", text="#1F2328", muted="#59636E", sep="#D1D9E0"),
        "dark": dict(accent="#77D5B7", strong="#F0F6FC", text="#E6EDF3", muted="#9198A1", sep="#274048"),
    }
    for name, palette in metrics_themes.items():
        svg = METRICS_SVG.format(aria=escape(aria, quote=True), books_count=books_count, cats_count=len(categories), **palette)
        (BRANDING / f"techlibrary-metrics-{name}.svg").write_text(svg, encoding="utf-8")


def build() -> tuple[str, int, list[str]]:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    dist = json.loads(DISTRIBUTION.read_text(encoding="utf-8"))
    public = [b for b in catalog["books"] if b["files"].get("pdf")]
    groups: dict[str, list[dict]] = defaultdict(list)
    for book in public:
        groups[book["category"]].append(book)
    order_list = catalog.get("category_order", [])
    order_idx = {name: i for i, name in enumerate(order_list)}
    categories = sorted(groups, key=lambda c: (order_idx.get(c, len(order_idx)), c.casefold()))
    metrics_alt = f"{len(public)} Livros · {len(categories)} Áreas do conhecimento · Idiomas: Português (Brasil) e Inglês"
    cat_list = "<br>\n".join(category_link(c) for c in categories)

    out = [
        '<p align="center"><picture>',
        '<source media="(prefers-color-scheme: dark)" srcset="assets/branding/techlibrary-header-dark.svg">',
        f'<img src="assets/branding/techlibrary-header-light.svg" alt="{escape(HEADER_ALT, quote=True)}" width="100%">',
        "</picture></p>",
        "",
        '<p align="center"><picture>',
        '<source media="(prefers-color-scheme: dark)" srcset="assets/branding/techlibrary-metrics-dark.svg">',
        f'<img src="assets/branding/techlibrary-metrics-light.svg" alt="{escape(metrics_alt, quote=True)}" width="559">',
        "</picture></p>",
        "",
        "<details>",
        "<summary><sub>Selecionar categoria</sub></summary>",
        "",
        "<p><sub>",
        cat_list,
        "</sub></p>",
        "</details>",
        "",
    ]
    divider = (
        '<picture>'
        '<source media="(prefers-color-scheme: dark)" srcset="assets/branding/divider-dark.svg">'
        '<img src="assets/branding/divider-light.svg" width="100%" height="1" alt="">'
        "</picture>"
    )
    for category in categories:
        icon = CATEGORY_ICONS[category]
        out += [
            f'### <img src="assets/branding/{icon}" width="20" height="20" alt=""> {category}',
            divider,
            "",
        ]
        for book in sorted(groups[category], key=lambda b: (b.get("display_order", 10**6), b["title"].casefold())):
            out.append(book_block(book, dist))
            out.append("")
    out += [
        "---",
        "",
        '<div align="center">',
        "",
        "## Tech Library",
        "",
        "<sub>Conhecimento organizado para a comunidade de tecnologia.</sub><br>"
        "<sub>Iniciativa independente, de caráter educacional e sem fins lucrativos, criada para apoiar estudantes e profissionais de tecnologia em sua jornada de aprendizado.<br>"
        '<a href="LICENSE">MIT License</a> · <a href="CONTRIBUTING.md">Contribuições</a> · <a href="COPYRIGHT.md">Direitos autorais</a> · <a href="THIRD_PARTY_NOTICES.md">Atribuições</a><br>'
        "Desenvolvido e mantido por Lucas Smizmaul.</sub>",
        "",
        "</div>",
        "",
    ]
    return "\n".join(out), len(public), categories


def main() -> int:
    text, books_count, categories = build()
    if "--stdout" in sys.argv:
        sys.stdout.write(text)
        return 0
    if "--check" in sys.argv:
        ok = README.read_text(encoding="utf-8") == text
        print("README.md atualizado" if ok else "README.md difere da saída gerada")
        return 0 if ok else 1
    write_dynamic_svgs(books_count, categories)
    README.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
