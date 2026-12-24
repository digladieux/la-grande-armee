"""Vignettes légères des dessins (-blanc.png, -plein.png) : <nom>-vignette.webp, 520 px de large.
Affichées en petit (cartes, portraits, choix des copains) à la place des PNG HD (1 à 2 Mo chacun) ;
les PNG HD restent utilisés pour l'affiche et l'impression.  Usage : python3 scripts/vignettes.py"""
import glob, os
from PIL import Image

LARGEUR = 520
n = avant = apres = 0
for src in sorted(glob.glob("public/images/personnages/*/*-blanc.png") + glob.glob("public/images/personnages/*/*-plein.png")):
    out = src[:-4] + "-vignette.webp"
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src):
        continue
    im = Image.open(src)
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if im.width > LARGEUR:
        im = im.resize((LARGEUR, round(im.height * LARGEUR / im.width)), Image.LANCZOS)
    im.save(out, quality=82, method=6)
    n += 1; avant += os.path.getsize(src); apres += os.path.getsize(out)
print(n, "vignettes,", avant // 2**20, "Mo ->", apres // 2**20, "Mo")
