#!/usr/bin/env python3
"""Valida a consistência do catálogo, dos arquivos e do README. Somente biblioteca padrão."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
infos: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        errors.append(msg)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


catalog = json.loads((ROOT / "catalog/books.json").read_text(encoding="utf-8"))
books = catalog["books"]
public = [b for b in books if b["files"].get("pdf")]
blocked = [b for b in books if not b["files"].get("pdf")]

# Catálogo

# Ordem editorial de categorias e livros
expected_cats = [
    "Engenharia e Arquitetura de Software",
    "Algoritmos e Fundamentos",
    "Web, Mobile e APIs",
    "DevOps e Cloud",
    "Dados, BI e Estatística",
    "Agilidade e Qualidade",
    "Carreira, Produto e Soft Skills",
    "Liderança e Cultura",
]
check(catalog.get("category_order") == expected_cats, "category_order diverge da ordem definitiva")
by_cat = {}
for b in public:
    check(isinstance(b.get("display_order"), int) and b["display_order"] >= 1, f"display_order inválido: {b['id']}")
    by_cat.setdefault(b["category"], []).append(b.get("display_order"))
check(set(by_cat) == set(expected_cats), "categorias públicas divergem das 8 esperadas")
for cat_name, orders in by_cat.items():
    check(sorted(orders) == list(range(1, len(orders) + 1)), f"display_order não sequencial em {cat_name}")

check(len(books) == 104, f"registros públicos: {len(books)} (esperado 104)")
check(len(public) == 104, f"PDFs aptos: {len(public)} (esperado 104)")
check(len(blocked) == 0, f"registros bloqueados na estrutura pública: {len(blocked)}")
internal_cat = ROOT.parent / "TechLibrary-operacional" / "catalog-internal.json"
if internal_cat.exists():
    ic = json.loads(internal_cat.read_text(encoding="utf-8"))["books"]
    ib = [b for b in ic if not b["files"].get("pdf")]
    check(len(ic) == 108 and len(ib) == 4, "catálogo interno operacional inconsistente")
    check(all(b["audit"]["publicationStatus"] == "blocked_personal_data" for b in ib), "bloqueados internos com status errado")
    for b in ib:
        check((ROOT.parent / "TechLibrary-operacional" / "blocked-covers" / Path(b["files"]["cover"]).name).is_file(), f"capa bloqueada ausente no operacional: {b['id']}")
check(len({b["id"] for b in books}) == len(books), "ids duplicados")
check({b["language"] for b in books} <= {"pt-BR", "en"}, "idioma fora de pt-BR/en")
for b in books:
    check(bool(b["files"].get("cover")), f"sem capa: {b['id']}")
    for key in ("title", "category", "language"):
        check(bool(b.get(key)), f"campo vazio {key}: {b['id']}")
    check(bool(b.get("authors") or b.get("contributors")), f"sem autoria/organização: {b['id']}")
for b in public:
    d = b.get("description", "")
    check(bool(d) and 40 <= len(d) <= 220, f"descrição ausente ou fora do tamanho: {b['id']} ({len(d)})")
    check(not b["title"].lower() in d.lower(), f"descrição repete o título: {b['id']}")
    url = b.get("official_url")
    if url is not None:
        p = urlparse(url)
        check(p.scheme == "https" and bool(p.netloc), f"official_url inválida: {b['id']}")
        check(not re.search(r"goodreads|google\.[a-z.]+/books|utm_|[?&]ref=|/ref=|aff|tag=|gclid|fbclid", url, re.I), f"official_url suspeita: {b['id']}")
for b in blocked:
    check("official_url" not in b and not b.get("description"), f"bloqueado com dados públicos: {b['id']}")

# Arquivos x catálogo
pdfs = {p.name for p in (ROOT / "books").glob("*.pdf")}
covers = {p.name for p in (ROOT / "assets/covers").glob("*.png")}
check(pdfs == {Path(b["files"]["pdf"]).name for b in public}, "PDFs em books/ divergem do catálogo")
check(covers == {Path(b["files"]["cover"]).name for b in books}, "capas divergem do catálogo")
check(len(list((ROOT / "books").iterdir())) == 104, "books/ contém arquivos além dos 104 PDFs")
for b in public:
    pdf = ROOT / b["files"]["pdf"]
    check(pdf.stat().st_size == b["audit"]["sizeBytes"], f"tamanho divergente: {b['id']}")
    check(sha256(pdf) == b["audit"]["pdfSha256"], f"SHA-256 divergente: {b['id']}")
    check(pdf.read_bytes()[:5] == b"%PDF-", f"não é PDF: {b['id']}")
    check(Path(b["files"]["cover"]).stem == pdf.stem, f"nome de capa diferente do PDF: {b['id']}")
for b in blocked:
    check(not list((ROOT / "books").glob(Path(b["source"]["pdfFilename"]).stem + "*")), f"PDF bloqueado presente: {b['id']}")

# releases
rel = json.loads((ROOT / "catalog/releases.json").read_text(encoding="utf-8"))
check(rel["assetCount"] == 104 == len(rel["assets"]), "releases.json: contagem")
check({a["bookId"] for a in rel["assets"]} == {b["id"] for b in public}, "releases.json diverge dos livros públicos")
check(rel["totalBytes"] == sum(b["audit"]["sizeBytes"] for b in public), "releases.json: total de bytes")

# Externas e alemão
check(not (ROOT / "catalog/external-references.json").exists(), "external-references.json ainda existe")
text_files = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".md", ".json", ".py", ".svg"} and ".git" not in p.parts]
for p in text_files:
    s = p.read_text(encoding="utf-8")
    if p.name != "validate.py":
        check("revolutionäre" not in s and "Die revolution" not in s and "die-revolutionare" not in s, f"conteúdo em alemão: {p.relative_to(ROOT)}")
for f in ROOT.rglob("*"):
    check("revolutionare" not in f.name, f"arquivo alemão: {f}")

# README
readme = (ROOT / "README.md").read_text(encoding="utf-8")
gen = subprocess.run([sys.executable, str(ROOT / "scripts/generate_readme.py"), "--stdout"], capture_output=True, text=True, check=True).stdout
check(readme == gen, "README.md diverge da geração")
gen2 = subprocess.run([sys.executable, str(ROOT / "scripts/generate_readme.py"), "--stdout"], capture_output=True, text=True, check=True).stdout
check(hashlib.sha256(gen.encode()).hexdigest() == hashlib.sha256(gen2.encode()).hexdigest(), "geração não reproduzível")
check(readme.count('width="82"') == 104, f"linhas de livro: {readme.count('width=\"80\"')}")
check("*" not in re.sub(r"\*\*.*?\*\*", "", readme), "asterisco solto no README")
check("### Tech Library" in readme, "rodapé sem Tech Library")
check(">Download<" not in readme and "· Download" not in readme, "link direto Download ainda presente no catálogo")
check(readme.count(">Ler online<") == 104, f"links Ler online: {readme.count('>Ler online<')}")
check("ABOUT" not in readme, "menção a ABOUT")
check("icon-cat-" in readme and "divider-light.svg" in readme, "ícones específicos ou divisórias verdes ausentes")
check("Buscar por título" not in readme and "techlibrary-search" not in readme, "controle de pesquisa presente na V1")
for needle in (
    "Livros e referências em tecnologia",
    "Selecionar categoria",
    "Ler online",
    "Conhecimento organizado para a comunidade de tecnologia.",
    "Desenvolvido e mantido por Lucas Smizmaul.",
):
    check(needle in readme, f"README sem: {needle}")
check(readme.count("Edição oficial") == sum(1 for b in public if b.get("official_url")), "links de edição oficial divergem")

# Links internos e âncoras (README e documentos)
def slug(t: str) -> str:
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"[^\w\- ]", "", t.strip().lower()).replace(" ", "-")

for doc in [ROOT / "README.md", *ROOT.glob("*.md")]:
    s = doc.read_text(encoding="utf-8")
    headings = {slug(h) for h in re.findall(r"^#{1,6}\s+(.*)$", s, re.M)}
    targets = re.findall(r'(?:href|src|srcset)="([^"]+)"', s) + re.findall(r"\]\(([^)\s]+)\)", s)
    for t in targets:
        if re.match(r"(https?:|mailto:)", t):
            continue
        if t.startswith("#"):
            check(unquote(t[1:]) in headings, f"âncora inexistente em {doc.name}: {t}")
        else:
            check((ROOT / unquote(t.split("#")[0])).exists(), f"link interno quebrado em {doc.name}: {t}")

# Documentação
for name in ("README.md", "LICENSE", "COPYRIGHT.md", "THIRD_PARTY_NOTICES.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md"):
    check((ROOT / name).is_file(), f"ausente: {name}")
check(not (ROOT / "ABOUT.md").exists(), "ABOUT.md não deve existir")
for p in ROOT.rglob("*"):
    if p.is_dir() and ".git" not in p.parts:
        check(any(p.iterdir()), f"diretório vazio: {p}")
notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
for b in blocked:
    check(b["title"] not in notices and b["title"] not in readme, f"título bloqueado em documento público: {b['title']}")
check("KAYOKG" in notices and "KAYOKG" in (ROOT / "LICENSE").read_text(encoding="utf-8"), "atribuição ao projeto de referência ausente")

# SVG
for svg in (ROOT / "assets/branding").glob("*.svg"):
    s = svg.read_text(encoding="utf-8")
    check("<script" not in s and "http://" not in s.replace("http://www.w3.org/2000/svg", ""), f"SVG com recurso externo: {svg.name}")
    for color in ("#14252E", "#77D5B7", "#329B83"):
        if svg.name.startswith("techlibrary-header"):
            check(color in s, f"{svg.name} sem {color}")

infos.append(f"registros={len(books)} públicos={len(public)} bloqueados={len(blocked)} capas={len(covers)} pdfs={len(pdfs)}")
infos.append(f"official_url={sum(1 for b in public if b.get('official_url'))}")
print("\n".join(infos))
if errors:
    print(f"\n{len(errors)} erro(s):")
    print("\n".join(f"- {e}" for e in errors))
    raise SystemExit(1)
print("Validação concluída sem erros.")
