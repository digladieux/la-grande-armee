# GIF à télécharger (boutique) : un GIF par entrée de src/data/gifs.json, fait à partir de la vidéo du look.
#   python3 scripts/gifs.py            → public/images/gifs/<perso>-<famille>.gif + apercu/<…>.webp (manquants seulement)
#   python3 scripts/gifs.py --tous     → les refait tous
# 600 px de large (vidéos en 708), 15 images/s, palette commune de 256 couleurs sans tramage (net, pas de grain).
import json, os, re, sys
import cv2
from PIL import Image

LARGEUR, PAS = 600, 2
chars = open("src/data/characters.ts").read()
for g in json.load(open("src/data/gifs.json")):
    nom = f"{g['perso']}-{g['famille']}"; out = f"public/images/gifs/{nom}.gif"
    apercu = f"public/images/gifs/apercu/{nom}.webp"
    if os.path.exists(out) and os.path.exists(apercu) and "--tous" not in sys.argv: continue
    # la vidéo du look : ligne video: juste après l'image <perso>/<famille>-blanc.png
    m = re.search(rf"images/personnages/{g['perso']}/{g['famille'].replace('-', '')}-blanc\.png'(?:(?!family:).)*?video: '([^']+)'", chars, re.S)
    if not m: print("pas de vidéo :", nom); continue
    c = cv2.VideoCapture("public/" + m.group(1)); fps = c.get(cv2.CAP_PROP_FPS) or 30; ims = []
    while True:
        ok, f = c.read()
        if not ok: break
        ims.append(Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)))
    ims = [i.resize((LARGEUR, round(i.height * LARGEUR / i.width)), Image.LANCZOS) for i in ims[::PAS]]
    h = ims[0].height; mont = Image.new("RGB", (LARGEUR, h * 4))
    for k in range(4): mont.paste(ims[k * len(ims) // 4], (0, k * h))
    pal = mont.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    q = [i.quantize(palette=pal, dither=Image.Dither.NONE) for i in ims]
    q[0].save(out, save_all=True, append_images=q[1:], duration=round(1000 * PAS / fps), loop=0)
    print(out, len(q), "images,", os.path.getsize(out) // 1024, "Ko")
    # aperçu de la page : petite image animée (WebP), légère et sans bouton lecture (contrairement à une vidéo)
    os.makedirs(os.path.dirname(apercu), exist_ok=True)
    pt = [i.resize((240, round(i.height * 240 / i.width)), Image.LANCZOS) for i in ims]
    pt[0].save(apercu, save_all=True, append_images=pt[1:], duration=round(1000 * PAS / fps), loop=0, quality=70, method=6)
    print(apercu, os.path.getsize(apercu) // 1024, "Ko")
