#!/usr/bin/env python3
"""
Affiches toutes faites ANIMÉES (une par famille) : sur l'affiche de la famille, chaque copain qui a une vidéo
pour cette famille s'anime à l'endroit exact où il est posé.

Pour chaque famille de sources/affiches/familles/recettes.json dont au moins un copain a une vidéo
(`video:` dans src/data/characters.ts) :
  1. recette « fond » : la même affiche sans les copains animés (pour une scène — copain + objets —
     on garde les objets : <famille>-scene-objets.png, la scène dont on a retiré le copain) ;
  2. position de chaque vidéo sur l'affiche, en % de la feuille : la vidéo couvre tout le cadre de la carte
     (708×1068), le détourage n'en est qu'une partie (sa boîte dans le cadre HD 1416×2136) ;
  3. écrit src/data/affiches-animees.json et sources/affiches/familles/fonds-animes.json (recettes des fonds).
Puis rendre les fonds :
    PLAYWRIGHT=… node sources/affiches/rendre-familles.mjs --fonds http://localhost:4321
et les convertir en public/images/modeles/animees/<famille>.webp (fait par ce script avec --webp).

    python3 scripts/affiches-animees.py [--webp] [famille ...]   (sans famille : toutes)
"""
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
REC = ROOT / "sources/affiches/familles/recettes.json"
FONDS = ROOT / "sources/affiches/familles/fonds-animes.json"
OUT = ROOT / "src/data/affiches-animees.json"
W, H = 1414.0, 1000.0  # feuille A paysage (rapport 1,414), unités arbitraires


def boite_dans_cadre(src):
    """Boîte (x0, y0, x1, y1) de l'image du membre dans le cadre HD de la carte (1416×2136)."""
    p = Path(src)
    slug, nom = p.parts[2], p.stem
    fam = nom.split("-")[0]
    plein = Image.open(PUB / f"images/personnages/{slug}/{fam}-plein.png")
    a = np.asarray(plein.getchannel("A"))
    bb = Image.fromarray(a).point(lambda v: 255 if v > 20 else 0).getbbox()
    if nom.endswith("-cutout"):
        return bb, plein.size
    # scène : on retrouve le détourage dans la scène (même échelle), d'où le décalage
    sc = np.asarray(Image.open(PUB / src).convert("RGBA")).astype(np.float32)
    cut = np.asarray(Image.open(PUB / f"images/personnages/{slug}/{fam}-cutout.png").convert("RGBA")).astype(np.float32)
    k = 0.25
    small = lambda im: cv2.resize(im[..., :3] * (im[..., 3:] / 255), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    r = cv2.matchTemplate(small(sc), small(cut), cv2.TM_SQDIFF)
    _, _, (mx, my), _ = cv2.minMaxLoc(r)
    best = None
    for dy in range(int(my / k) - 6, int(my / k) + 7):
        for dx in range(int(mx / k) - 6, int(mx / k) + 7):
            if dx < 0 or dy < 0 or dx + cut.shape[1] > sc.shape[1] or dy + cut.shape[0] > sc.shape[0]:
                continue
            m = cut[..., 3] > 200
            e = np.abs(sc[dy : dy + cut.shape[0], dx : dx + cut.shape[1], :3][m] - cut[..., :3][m]).mean()
            if best is None or e < best[0]:
                best = (e, dx, dy)
    _, dx, dy = best
    x0, y0 = bb[0] - dx, bb[1] - dy
    # sans le copain : objets seuls (pour le fond)
    objets = sc.copy()
    zone = objets[dy : dy + cut.shape[0], dx : dx + cut.shape[1], 3]
    enleve = np.zeros(sc.shape[:2], np.uint8)
    enleve[dy : dy + cut.shape[0], dx : dx + cut.shape[1]] = cut[..., 3] > 20
    zone[cut[..., 3] > 20] = 0
    # trou laissé dans les objets (le copain était devant) : rebouché en prolongeant le dessin des objets
    reste = (objets[..., 3] > 20).astype(np.uint8)
    ferme = np.zeros_like(reste)
    cnts, _ = cv2.findContours(reste, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        cv2.fillPoly(ferme, [cv2.convexHull(np.vstack([c for c in cnts if cv2.contourArea(c) > 500] or cnts))], 1)
    trou = (ferme > 0) & (enleve > 0) & (reste == 0)
    if trou.any():
        rgb = np.ascontiguousarray(objets[..., :3].astype(np.uint8))
        rgb = cv2.inpaint(rgb, trou.astype(np.uint8) * 255, 15, cv2.INPAINT_TELEA)
        objets[..., :3] = np.where(trou[..., None], rgb, objets[..., :3])
        objets[..., 3] = np.where(trou, 255, objets[..., 3])
    sortie = PUB / src.replace("-scene.png", "-scene-objets.png")
    # décor refait à la main quand le rebouchage automatique est trop flou (mur d'enceintes de Fred GloryOwl :
    # rempli avec des morceaux du mur lui-même, scripts de retouche dans sources/affiches/familles/)
    retouche = ROOT / "sources/affiches/familles" / f"{slug}-{fam}-objets-retouche.png"
    if retouche.exists():
        Image.open(retouche).save(sortie, optimize=True)
    else:
        Image.fromarray(objets.astype(np.uint8)).save(sortie, optimize=True)
    return (x0, y0, x0 + sc.shape[1], y0 + sc.shape[0]), plein.size


# Familles dont l'affiche toute faite reste fixe (choix d'Elora)
SANS_ANIMATION = {"botefragile", "branquignol", "ludick"}
# Copains qui restent fixes sur l'affiche animée de leur famille : décor impossible à refaire proprement
# derrière eux (Fred GloryOwl devant son mur d'enceintes)
FIXES = set()
MASQUES = Path.home() / ".cache/lga/masques"  # binaire compilé de scripts/video/masques.swift


def detourer_vision(choix):
    """Détourage de macOS (« copier le sujet », Vision) : comprend le dessin, donc un kimono blanc reste opaque
    et le fond vu entre les jambes, sous un bras, derrière une cape… devient transparent."""
    import subprocess, tempfile
    src = ROOT / "scripts/video/masques.swift"
    if not MASQUES.exists() or MASQUES.stat().st_mtime < src.stat().st_mtime:
        MASQUES.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swiftc", "-O", str(src), "-o", str(MASQUES)], check=True, capture_output=True)
    d = Path(tempfile.mkdtemp())
    subprocess.run([str(MASQUES), str(d), *map(str, choix)], check=True, capture_output=True)
    frames = []
    for f in choix:
        m = d / Path(f).name
        if not m.exists():
            return None  # pas de sujet trouvé : on garde l'ancien détourage
        im = Image.open(f).convert("RGB")
        im.putalpha(Image.open(m).convert("L").resize(im.size, Image.LANCZOS))
        frames.append(im)
    return frames


PAS = 2  # une image sur 2 → 15 i/s
ECHELLE = 0.5  # cadre de la carte 708×1068 → 354×534 (largement assez pour l'aperçu)


def original(video):
    """Vidéo d'origine (fond gris clair, avant passage au blanc) correspondant à une vidéo du site, et son recadrage."""
    import subprocess, tempfile
    slug = Path(video).parts[-2]
    d = ROOT / "sources/videos/originaux" / slug
    d.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        def image(v, out):
            subprocess.run(["swift", str(ROOT / "scripts/video/image.swift"), str(v), out, "1.0"], check=True, capture_output=True)
            return np.asarray(Image.open(out).convert("RGB")).astype(np.int16)
        ref = image(PUB / video, t + "/ref.png")
        dark = ref.min(2) < 150
        best = None
        cands = sorted(d.glob("*.mp4"))
        # première version de la vidéo dans l'historique git (avant son passage au blanc)
        rel = f"public/{video}"
        h = subprocess.run(["git", "log", "--format=%h", "--diff-filter=A", "--", rel], capture_output=True, text=True, cwd=ROOT).stdout.split()
        if h:
            cache = ROOT / "sources/videos/originaux" / slug / f"git-{Path(video).stem}.mp4"
            if not cache.exists():
                data = subprocess.run(["git", "show", f"{h[-1]}:{rel}"], capture_output=True, cwd=ROOT).stdout
                if data:
                    cache.write_bytes(data)
            if cache.exists():
                cands.append(cache)
        for o in cands:
            if "ancien" in o.stem:
                continue
            try:
                a = image(o, t + "/o.png")
            except Exception:
                continue
            if a.shape != ref.shape:
                continue
            lum = a.mean(2)
            r = np.where(np.median(lum, 1) < 251)[0]
            c = np.where(np.median(lum, 0) < 251)[0]
            boxes = [None]
            if len(r) > 100 and len(c) > 100 and (r[0] > 4 or c[0] > 4):
                boxes.append((int(c[0]), int(r[0]), int(c[-1]) + 1, int(r[-1]) + 1))
            for box in boxes:  # vidéo recadrée sur la carte (marge autour) ou non
                b = a if box is None else np.asarray(Image.fromarray(a.astype(np.uint8)).crop(box).resize((ref.shape[1], ref.shape[0]))).astype(np.int16)
                e = np.abs(b - ref).max(2)[dark].mean()
                if best is None or e < best[0]:
                    best = (e, o, box)
    if best is None or best[0] > 40:
        return None
    return best[1], best[2]


def fond_gris(frame, box, size):
    """Pixels du fond gris clair de la vidéo d'origine (le dessin, lui, a des blancs purs)."""
    im = Image.open(frame).convert("RGB")
    if box:
        im = im.crop(box)
    a = np.asarray(im.resize(size)).astype(np.int16)
    mn = a.min(2)
    return (mn >= 224) & (mn <= 247) & ((a.max(2) - mn) <= 9)


def boucher_trous(f, gris):
    """Fond enfermé dans le dessin (entre les jambes, sous un bras…) : blanc ici, gris dans la vidéo d'origine."""
    a = np.asarray(f).copy()
    rgb = a[..., :3].astype(np.int16)
    blanc = (rgb.min(2) >= 240) & ((rgb.max(2) - rgb.min(2)) <= 10) & (a[..., 3] > 0)
    n, lab, st, _ = cv2.connectedComponentsWithStats(blanc.astype(np.uint8), connectivity=4)
    if n <= 1:
        return f
    part = np.bincount(lab.ravel(), weights=gris.ravel().astype(np.float64), minlength=n) / np.maximum(st[:, 4], 1)
    ok = (part > 0.5) & (st[:, 4] >= 150)
    ok[0] = False
    trou = ok[lab]
    if not trou.any():
        return f
    autour = (cv2.dilate(trou.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~trou
    clair = rgb.min(2).astype(np.float32)
    al = a[..., 3].astype(np.float32)
    al[trou] = 0
    al[autour] = np.minimum(al[autour], np.clip((255 - clair[autour]) / 60, 0, 1) * 255)
    a[..., 3] = al.astype(np.uint8)
    return Image.fromarray(a)


def animer(video, plein=None):
    """Vidéo (fond blanc) → WebP animé détouré, recadré sur ce qui bouge ; renvoie (chemin, boîte en fraction du cadre)."""
    sys.path.insert(0, str(ROOT / "scripts/video"))
    import bustes  # détourage par remplissage depuis les bords (comme les bustes animés)

    sortie = video.replace(".mp4", "-affiche.webp")
    cache = ROOT / "sources/videos/affiches" / (Path(sortie).parts[-2] + "-" + Path(sortie).stem + "-v4.json")
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists() and (PUB / sortie).exists() and (PUB / sortie).stat().st_mtime > (PUB / video).stat().st_mtime:
        return sortie, tuple(json.loads(cache.read_text()))
    nom = Path(video).stem + "-" + Path(video).parts[-2]
    files = bustes.images(PUB / video, "affiche-" + nom)
    choix = files[2 * PAS :: PAS]
    frames = detourer_vision(choix)
    if not frames:
        # repli : remplissage depuis les bords + trous bouchés grâce à la vidéo d'origine (fond gris)
        print("  (détourage Vision impossible, ancien détourage pour", video, ")")
        frames = [bustes.detourer(f) for f in choix]
        fw, fh = frames[0].size
        orig = original(video)
        if orig:
            ofiles = bustes.images(orig[0], "orig-" + nom)[2 * PAS :: PAS]
            frames = [boucher_trous(f, fond_gris(o, orig[1], (fw, fh))) for f, o in zip(frames, ofiles)]
    fw, fh = frames[0].size
    boite = None
    for f in frames:
        b = f.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
        if b:
            boite = b if boite is None else (min(boite[0], b[0]), min(boite[1], b[1]), max(boite[2], b[2]), max(boite[3], b[3]))
    x0, y0, x1, y1 = boite
    taille = (round((x1 - x0) * ECHELLE), round((y1 - y0) * ECHELLE))
    sortie = video.replace(".mp4", "-affiche.webp")
    out = [f.crop(boite).resize(taille, Image.LANCZOS) for f in frames]
    out[0].save(PUB / sortie, save_all=True, append_images=out[1:], duration=round(1000 / 30 * PAS), loop=0, quality=75, method=4)
    print(" ", sortie, len(out), "images", (PUB / sortie).stat().st_size // 1024, "Ko")
    boite = (x0 / fw, y0 / fh, x1 / fw, y1 / fh)
    cache.write_text(json.dumps(boite))
    return sortie, boite


def main():
    ts = (ROOT / "src/data/characters.ts").read_text()
    videos = {}
    for bloc in ts.split("family:")[1:]:
        im = re.search(r"'images/personnages/([a-z]+/[a-z0-9-]+)-blanc\.png'", bloc)
        vi = re.search(r"video: '([^']+)'", bloc)
        if im and vi:
            videos[im.group(1)] = vi.group(1)
    recettes = json.loads(REC.read_text())
    data, fonds = {}, {}
    seules = [a for a in sys.argv[1:] if not a.startswith("--")]
    for fam, r in recettes.items():
        if fam in SANS_ANIMATION:
            continue
        if seules and fam not in seules:
            continue
        anim, reste = [], []
        for m in r["members"]:
            slug = m["src"].split("/")[2]
            look = m["src"].split("/")[3].replace("-cutout.png", "").replace("-scene.png", "")
            v = videos.get(f"{slug}/{look}")
            if not v or (fam, slug) in FIXES:
                reste.append(m)
                continue
            (x0, y0, x1, y1), (cw, ch) = boite_dans_cadre(m["src"])
            p = m["p"]
            h = p["h"] / 100 * H
            s = h / (y1 - y0)
            w = (x1 - x0) * s
            left, top = p["x"] / 100 * W - w / 2, p["y"] / 100 * H - h
            fl = left - x0 * s
            if p.get("flip"):
                fl = left - (cw - x1) * s
            # cadre de la carte sur l'affiche, puis la partie animée (détourée, recadrée) dans ce cadre
            cx, cy, cwp, chp = fl, top - y0 * s, cw * s, ch * s
            src, (a0, b0, a1, b1) = animer(v, PUB / f"images/personnages/{slug}/{look}-plein.png")
            if p.get("flip"):
                a0, a1 = 1 - a1, 1 - a0
            anim.append(
                dict(
                    slug=slug,
                    src=src,
                    x=round((cx + a0 * cwp) / W * 100, 3),
                    y=round((cy + b0 * chp) / H * 100, 3),
                    w=round((a1 - a0) * cwp / W * 100, 3),
                    h=round((b1 - b0) * chp / H * 100, 3),
                    z=2 * p["z"],
                    flip=bool(p.get("flip")),
                )
            )
            if m["src"].endswith("-scene.png"):
                reste.append({**m, "src": m["src"].replace("-scene.png", "-scene-objets.png")})
        if not anim:
            continue
        fonds[fam] = {**r, "members": reste}
        # copains fixes, objets de scène et accessoires : aussi en calques, à leur profondeur
        # (un copain fixe placé devant un copain animé reste devant)
        calques = []
        d = PUB / f"images/modeles/animees/{fam}"
        d.mkdir(parents=True, exist_ok=True)
        for k, m in enumerate(reste + (r.get("accessories") or [])):
            p = m["p"]
            im = Image.open(PUB / m["src"]).convert("RGBA")
            h = p["h"] / 100 * H
            w = h * im.width / im.height
            px = (round(w / W * 1400 * 1.5), round(h / H * 990 * 1.5))
            nom = f"images/modeles/animees/{fam}/{k}.webp"
            im.resize(px, Image.LANCZOS).save(PUB / nom, quality=85, method=6)
            objets = m["src"].endswith("-scene-objets.png")
            calques.append(
                dict(
                    src=nom,
                    x=round((p["x"] / 100 * W - w / 2) / W * 100, 3),
                    y=round((p["y"] / 100 * H - h) / H * 100, 3),
                    w=round(w / W * 100, 3),
                    h=round(h / H * 100, 3),
                    z=2 * p["z"] - (1 if objets else 0),
                    flip=bool(p.get("flip")),
                )
            )
        data[fam] = dict(fond=f"images/modeles/animees/{fam}.webp", videos=anim, calques=calques)
        print(fam, len(anim), "vidéo(s)")
    # on complète les familles déjà faites (les autres restent telles quelles)
    if seules:
        data = {**(json.loads(OUT.read_text()) if OUT.exists() else {}), **data}
        fonds = {**(json.loads(FONDS.read_text()) if FONDS.exists() else {}), **fonds}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    FONDS.write_text(json.dumps(fonds, ensure_ascii=False, indent=1))
    if "--webp" in sys.argv:
        (PUB / "images/modeles/animees").mkdir(parents=True, exist_ok=True)
        for fam in data:
            if seules and fam not in seules:
                continue
            j = ROOT / f"sources/affiches/familles/fonds/{fam}.jpg"
            Image.open(j).convert("RGB").resize((1400, 990), Image.LANCZOS).save(PUB / data[fam]["fond"], quality=82)


if __name__ == "__main__":
    main()
