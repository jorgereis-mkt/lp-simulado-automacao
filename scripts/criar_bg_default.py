"""Gera as 2 imagens default pra assets/backgrounds/_default/ (desktop + mobile).

Cor: gradient azul Estrategia (#221E51 -> #1C003C). Sem texto sobreposto.
Time substitui pela imagem do orgao caso a caso.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

OUT_DIR = Path(__file__).resolve().parents[1] / "assets" / "backgrounds" / "_default"

COLOR_TOP = (34, 30, 81)     # #221E51
COLOR_BOTTOM = (28, 0, 60)   # #1C003C


def gradient_image(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h), COLOR_TOP)
    px = img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(COLOR_TOP[0] * (1 - t) + COLOR_BOTTOM[0] * t)
        g = int(COLOR_TOP[1] * (1 - t) + COLOR_BOTTOM[1] * t)
        b = int(COLOR_TOP[2] * (1 - t) + COLOR_BOTTOM[2] * t)
        for x in range(w):
            px[x, y] = (r, g, b)
    return img


def make(name: str, w: int, h: int) -> Path:
    img = gradient_image(w, h)
    out = OUT_DIR / f"{name}.webp"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img.save(out, "WEBP", quality=85)
    print(f"  {out.name}: {w}x{h}  ({out.stat().st_size // 1024} KB)")
    return out


def main() -> None:
    print(f"Gerando backgrounds em {OUT_DIR}")
    make("desktop", 1920, 1080)
    make("mobile", 1080, 1920)


if __name__ == "__main__":
    main()
