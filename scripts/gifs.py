# GIF à télécharger (boutique) : un GIF par entrée de src/data/gifs.json, fait à partir de la vidéo du look.
#   python3 scripts/gifs.py            → public/images/gifs/<perso>-<famille>.gif + apercu/<…>.webp (manquants seulement)
#   python3 scripts/gifs.py --tous     → les refait tous
# Largeur de la vidéo (708 px), toutes les images (30 i/s), palette commune sans tramage (net, pas de grain),
# images « différentielles » (seuls les pixels qui bougent sont réécrits). Aperçus WebP de 320 px, 30 i/s.
import json, os, re, sys
import cv2
import numpy as np
from PIL import Image

# Largeur réduite (420) pour tenir dans la limite de GitHub Pages ; toujours 30 images/s (fluide)
LARGEUR, APERCU, TOLERANCE = 420, 280, 24
chars = open("src/data/characters.ts").read()
for g in json.load(open("src/data/gifs.json")):
    nom = f"{g['perso']}-{g['famille']}"; out_path = out = f"public/images/gifs/{nom}.gif"
    apercu = f"public/images/gifs/apercu/{nom}.webp"
    if os.path.exists(out) and os.path.exists(apercu) and "--tous" not in sys.argv: continue
    # la vidéo du look : ligne video: juste après l'image <perso>/<famille>-blanc.png
    m = re.search(rf"images/personnages/{g['perso']}/{g['famille'].replace('-', '')}-blanc\.png'(?:(?!family:).)*?video: '([^']+)'", chars, re.S)
    if not m: print("pas de vidéo :", nom); continue
    c = cv2.VideoCapture("public/" + m.group(1)); fps = c.get(cv2.CAP_PROP_FPS) or 30; ims = []
    while True:
        ok, f = c.read()
        if not ok: break
        ims.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    # toutes les images (fluide), à la largeur de la vidéo (le plus net possible)
    L = min(LARGEUR, ims[0].shape[1])
    fr = [cv2.resize(i, (L, round(i.shape[0] * L / i.shape[1])), interpolation=cv2.INTER_AREA) if L != i.shape[1] else i for i in ims]
    # palette commune (256 couleurs moins 1 pour la transparence), prise sur 8 images, sans tramage
    pal = Image.fromarray(np.vstack([fr[k * len(fr) // 8] for k in range(8)])).quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    P = np.array(pal.getpalette()[:765]).reshape(255, 3)
    palette = pal.getpalette()[:765] + [0, 0, 0]
    # GIF « différentiel » : seuls les pixels qui changent sont réécrits (les autres transparents) : bien plus léger
    out, vu = [], None
    for k, a in enumerate(fr):
        if k:
            a = np.where((np.abs(a.astype(int) - vu.astype(int)).max(2) <= TOLERANCE)[..., None], vu, a)
        q = np.asarray(Image.fromarray(a).quantize(palette=pal, dither=Image.Dither.NONE))
        rgb = P[q].astype(np.uint8)
        b = q.copy()
        if k:
            pareil = (rgb == vu).all(2)
            b[pareil] = 255
            vu = np.where(pareil[..., None], vu, rgb)
        else:
            vu = rgb
        im = Image.fromarray(b.astype(np.uint8)); im.putpalette(palette); out.append(im)
    out[0].save(out_path, save_all=True, append_images=out[1:], duration=round(1000 / fps), loop=0, transparency=255, disposal=1)
    print(out_path, len(out), "images,", os.path.getsize(out_path) // 1024, "Ko")
    # aperçu de la page : petite image animée (WebP), fluide, nette sur téléphone, sans bouton lecture
    os.makedirs(os.path.dirname(apercu), exist_ok=True)
    pt = [Image.fromarray(i).resize((APERCU, round(i.shape[0] * APERCU / i.shape[1])), Image.LANCZOS) for i in ims]
    pt[0].save(apercu, save_all=True, append_images=pt[1:], duration=round(1000 / fps), loop=0, quality=72, method=6)
    print(apercu, os.path.getsize(apercu) // 1024, "Ko")
