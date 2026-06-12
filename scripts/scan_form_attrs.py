"""Varre paginas do WP /concursos, extrai todos os atributos usados em
[formulario_estrategia ...] e tabula a frequencia de cada chave + exemplos de valor.
Objetivo: descobrir se algum form passa LISTA DE OPCOES por atributo (=> molde editavel possivel)."""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import wp_client

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

SHORTCODE_RE = re.compile(r"\[formulario_estrategia\b([^\]]*)\]")
ATTR_RE = re.compile(r'(\w+)\s*=\s*"([^"]*)"')

attr_keys = Counter()
attr_values = defaultdict(set)
layout_counter = Counter()
pages_with_form = 0
total_pages = 0

per_page = 100
page = 1
while True:
    try:
        items = wp_client.get("pages", params={
            "per_page": per_page, "page": page, "context": "edit",
            "status": "publish", "_fields": "id,slug,content",
        })
    except Exception as e:
        print(f"parou na page {page}: {e}")
        break
    if not items:
        break
    for it in items:
        total_pages += 1
        raw = (it.get("content") or {}).get("raw", "") or ""
        found = SHORTCODE_RE.findall(raw)
        if not found:
            continue
        pages_with_form += 1
        for attrs_str in found:
            pairs = ATTR_RE.findall(attrs_str)
            for k, v in pairs:
                attr_keys[k] += 1
                if len(attr_values[k]) < 12:
                    attr_values[k].add(v)
                if k == "layout":
                    layout_counter[v] += 1
    if len(items) < per_page:
        break
    page += 1
    if page > 30:
        print("cap de 30 paginas atingido")
        break

print(f"\nPaginas varridas: {total_pages}  |  com formulario: {pages_with_form}\n")
print("=== Atributos usados (freq) ===")
for k, n in attr_keys.most_common():
    exemplos = " | ".join(sorted(attr_values[k]))[:160]
    print(f"  {k:24} x{n:<4}  ex: {exemplos}")

print("\n=== Layouts usados (freq) ===")
for lay, n in layout_counter.most_common():
    print(f"  {lay:36} x{n}")
