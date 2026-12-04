# Intègre de nouvelles tenues DANS la foule de la grande affiche, sans déplacer celles déjà placées.
#   python3 sources/affiches/banniere-integrer.py sources/affiches/donnees placement.json sortie.jpg graine iters famille [famille…]
# Chaque nouvelle tenue choisit une rangée (profondeur), une place et une taille : elle passe devant sa rangée
# et derrière les suivantes. Sans le décor de sa carte (détourage seul).
# Contraintes : tous les visages (anciens et nouveaux) visibles, pancartes lisibles, jambes de Dim visibles,
# rien hors de l'affiche, pas deux fois le même copain ou la même famille côte à côte.
# Écrit sortie.jpg (sans titre), sortie.json ([clé, échelle, x, y, rangée] dans l'ordre de dessin) et sortie_dbg.jpg.
import json, math, random, sys
import numpy as np, cv2
from PIL import Image, ImageDraw

S, placement, out, seed, iters = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
FAMILLES = set(sys.argv[6:])
src = open("sources/affiches/banniere.py").read().split("rnd=random.Random(seed)")[0]
sys.argv = ["x", S, "/dev/null", "0", "0"]
ARGS = (S, placement, out, seed, iters)
exec(src)                        # looks (avec face, lo, im…), W, H, TITLE, K, rows_def, PANNEAUX, PIEDS
S, placement, out, seed, iters = ARGS
K = 8
par_cle = {l["key"]: l for l in looks}
anciens = json.load(open(placement))           # [clé, s, x, y] dans l'ordre des emplacements
bornes = np.cumsum([n for _, _, n in rows_def])  # fin de chaque rangée

# nouvelles tenues : détourage recalé dans le cadre de la carte
alls = json.load(open(f"{S}/looks.json")); faces = json.load(open(f"{S}/faces.json"))
nouveaux = []
for i, l in enumerate(alls):
    if l["family"] not in FAMILLES: continue
    key = l["image"].split("/")[2] + "/" + l["image"].split("/")[-1].replace("-blanc.png", "")
    C = Image.open("public/" + l["cutout"]).convert("RGBA"); P = Image.open("public/" + l["cutout"].replace("-cutout", "-plein")).convert("RGBA")
    a = np.asarray(P.convert("L"), np.float32); b = np.asarray(C.convert("L"), np.float32)
    m = (np.asarray(C)[..., 3] > 200).astype(np.uint8)
    _, _, loc, _ = cv2.minMaxLoc(cv2.matchTemplate(a, b, cv2.TM_SQDIFF, mask=m))
    fr = Image.new("RGBA", P.size, (0, 0, 0, 0)); fr.paste(C, loc)
    fx, fy, fw = faces[str(i)]
    nouveaux.append(dict(key=key, slug=key.split("/")[0], family=l["family"], im=fr, zoom=l["zoom"],
                         lo=fr.resize((708, 1068)).getchannel("A").point(lambda v: 255 if v > 100 else 0),
                         face=(fx / 100 * 708, fy / 100 * 1068, max(fw, 7) / 100 * 708 * 0.55)))

def masque(lo, s):
    return np.asarray(lo.resize((max(1, int(708 * s / K)), max(1, int(1068 * s / K))), Image.NEAREST)) > 0
def coller(lab, m, x, y, v):
    h, w = m.shape; x, y = x // K, y // K
    x0, y0, x1, y1 = max(0, x), max(0, y), min(lab.shape[1], x + w), min(lab.shape[0], y + h)
    if x1 > x0 and y1 > y0: lab[y0:y1, x0:x1][m[y0 - y:y1 - y, x0 - x:x1 - x]] = v
def disque(cx, cy, r):
    yy, xx = np.mgrid[int(cy - r): int(cy + r) + 1, int(cx - r): int(cx + r) + 1]
    ok = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r) & (xx >= 0) & (yy >= 0) & (xx < W // K) & (yy < H // K)
    return yy[ok], xx[ok]

# anciens : masques, visages, pancartes, jambes (fixes)
A = []
for idx, (key, s, x, y) in enumerate(anciens):
    l = par_cle[key]; m = masque(l["lo"], s)
    e = dict(key=key, slug=l["slug"], family=l["family"], m=m, x=x, y=y, s=s, rang=int(np.searchsorted(bornes, idx, "right")))
    fx, fy, r = l["face"]; e["zone"] = disque((x + fx * s) / K, (y + fy * s) / K, r * s / K)
    if key in PANNEAUX:
        a0, b0, a1, b1 = PANNEAUX[key]; pts = [(u, w) for w in range(int(b0 * 1068), int(b1 * 1068), 8) for u in range(int(a0 * 708), int(a1 * 708), 8) if l["lo"].getpixel((u, w))]
        e["panneau"] = (np.array([int((y + w * s) / K) for u, w in pts]), np.array([int((x + u * s) / K) for u, w in pts]))
    if "pieds" in l:
        _, haut, bougie, _ = l["pieds"]; pts = [(u, w) for w in range(int(haut), int(bougie), 6) for u in range(0, 708, 6) if l["lo"].getpixel((u, w))]
        e["jambes"] = (np.array([int((y + w * s) / K) for u, w in pts]), np.array([int((x + u * s) / K) for u, w in pts]))
    A.append(e)
for e in A:
    for z in ("zone", "panneau", "jambes"):
        if z in e: yy, xx = e[z]; ok = (yy >= 0) & (xx >= 0) & (yy < H // K) & (xx < W // K); e[z] = (yy[ok], xx[ok])
pieds_d = [i for i, e in enumerate(A) if "jambes" in e]
ordre_anciens = pieds_d + [i for i in range(len(A)) if i not in pieds_d]

def vis(lab, zone, v):
    yy, xx = zone; return (lab[yy, xx] == v).mean() if len(yy) else 1.0
def peindre(pos):
    lab = np.zeros((H // K, W // K), np.int16)
    G = []
    for n, (X, Y, b, d) in zip(nouveaux, pos):
        s = b * n["zoom"] / 708; fx, fy, _ = n["face"]
        G.append((s, int(X - fx * s), int(Y - (fy + 0.12 * 708 / n["zoom"]) * s)))
    # ordre : jambes de Dim, puis chaque rangée suivie des nouveaux de cette rangée (du fond vers l'avant)
    seq = [("a", i) for i in pieds_d]
    for r in range(len(rows_def)):
        seq += [("a", i) for i in range(len(A)) if A[i]["rang"] == r and i not in pieds_d]
        seq += sorted([("n", k) for k in range(len(pos)) if pos[k][3] == r], key=lambda t: pos[t[1]][1])
    for t, i in seq:
        if t == "a": e = A[i]; coller(lab, e["m"], e["x"], e["y"], i + 1)
        else:
            s, x, y = G[i]; coller(lab, masque(nouveaux[i]["lo"], s), x, y, 1000 + i)
    return lab, G, seq
base = peindre([])[0]
ref = {i: vis(base, A[i]["zone"], i + 1) for i in range(len(A))}
ref_p = {i: vis(base, A[i]["panneau"], i + 1) for i in range(len(A)) if "panneau" in A[i]}
ref_j = {i: vis(base, A[i]["jambes"], i + 1) for i in pieds_d}

def evaluer(pos):
    lab, G, seq = peindre(pos); pen = 0; vn = []
    for i, e in enumerate(A):   # les anciens ne doivent rien perdre
        pen += max(0, min(0.9, ref[i]) - vis(lab, e["zone"], i + 1)) * 40
        if i in ref_p: pen += max(0, min(0.85, ref_p[i]) - vis(lab, e["panneau"], i + 1)) * 30
        if i in ref_j: pen += max(0, ref_j[i] - 0.05 - vis(lab, e["jambes"], i + 1)) * 30
    for k, n in enumerate(nouveaux):
        s, x, y = G[k]; fx, fy, r = n["face"]
        v = vis(lab, disque((x + fx * s) / K, (y + fy * s) / K, r * s / K), 1000 + k); vn.append(v)
        pen += max(0, 0.92 - v) ** 1.5 * 15
        bb = n["lo"].getbbox(); pen += (max(0, -(x + bb[0] * s)) + max(0, x + bb[2] * s - W)) / 30
        # tête sous le titre
        pen += max(0, TITLE + 60 - (y + bb[1] * s)) / 20
    for a in range(len(pos)):
        for b in range(a + 1, len(pos)):
            if math.hypot(pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]) < 900:
                if nouveaux[a]["slug"] == nouveaux[b]["slug"]: pen += 3
                if nouveaux[a]["family"] == nouveaux[b]["family"]: pen += 1.5
    # voisins anciens : même copain tout près
    for k, (X, Y, b, d) in enumerate(pos):
        fx, fy, _ = nouveaux[k]["face"]
        for e in A:
            if e["slug"] == nouveaux[k]["slug"]:
                l = par_cle[e["key"]]; ex = e["x"] + l["face"][0] * e["s"]; ey = e["y"] + l["face"][1] * e["s"]
                if math.hypot(ex - X, ey - Y) < 700: pen += 2
    return pen, vn, G, seq

rnd = random.Random(seed)
def hasard():
    d = rnd.randrange(len(rows_def)); y, b, n = rows_def[d]
    return [rnd.uniform(0.07 * W, 0.93 * W), TITLE + y + rnd.uniform(-0.25, 0.1) * b, b * rnd.uniform(0.85, 1.0), d]
pos = [hasard() for _ in nouveaux]
pen, vn, G, seq = evaluer(pos)
for it in range(iters):
    avant = [p[:] for p in pos]; k = rnd.randrange(len(pos)); r = rnd.random()
    if r < 0.2: pos[k] = hasard()
    elif r < 0.3:
        j = rnd.randrange(len(pos)); pos[k], pos[j] = pos[j], pos[k]
        for q in (k, j):   # échange de place : on garde l'échelle de la rangée
            pass
    else:
        X, Y, b, d = pos[k]; y0, b0, _ = rows_def[d]
        pos[k] = [X + rnd.gauss(0, 0.15 * b0), min(TITLE + y0 + 0.15 * b0, max(TITLE + y0 - 0.35 * b0, Y + rnd.gauss(0, 0.06 * b0))),
                  min(1.05 * b0, max(0.8 * b0, b + rnd.gauss(0, 0.03 * b0))), d]
    p2, v2, g2, s2 = evaluer(pos)
    if p2 <= pen: pen, vn, G, seq = p2, v2, g2, s2
    else: pos = avant
    if it % 500 == 0: print(it, round(pen, 2), flush=True)
pen, vn, G, seq = evaluer(pos)
print("pénalité", round(pen, 2), "rangées", sorted(p[3] for p in pos), [(n["key"], round(v, 2)) for n, v in zip(nouveaux, vn)])

# rendu
cols = ["#c9e6c7", "#fbd2c6", "#fdf8e3", "#e3d1f9", "#fcefbe", "#fcdab4", "#d4e9f8"]
bg = Image.new("RGB", (W, H)); d = ImageDraw.Draw(bg)
a = math.radians(-50); dx, dy = math.sin(a), -math.cos(a); L = abs(W * math.sin(a)) + abs(H * math.cos(a)); band = 0.06 * L
for k in range(-int(L / band) - 2, int(L / band) + 3):
    t0 = -L / 2 + k * band; t1 = t0 + band
    d.polygon([(W / 2 + dx * t - dy * e, H / 2 + dy * t + dx * e) for t, e in ((t0, -L), (t0, L), (t1, L), (t1, -L))], fill=cols[k % 7])
canvas = bg.convert("RGBA"); res = []
for t, i in seq:
    if t == "a":
        e = A[i]; l = par_cle[e["key"]]; s, x, y = e["s"], e["x"], e["y"]; src_im = l["im"]; res.append([e["key"], s, x, y, e["rang"]])
    else:
        s, x, y = G[i]; src_im = nouveaux[i]["im"]; res.append([nouveaux[i]["key"], s, x, y, pos[i][3]])
    im = src_im.resize((int(708 * s), int(1068 * s)), Image.LANCZOS); canvas.paste(im, (x, y), im)
canvas.convert("RGB").save(out, quality=92)
json.dump(res, open(out.rsplit(".", 1)[0] + ".json", "w"))
dbg = canvas.copy(); dd = ImageDraw.Draw(dbg)
for (s, x, y), n, v in zip(G, nouveaux, vn):
    fx, fy, r = n["face"]; cx, cy, rr = x + fx * s, y + fy * s, r * s
    dd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(220, 0, 0, 255) if v < 0.85 else (0, 170, 0, 255), width=10)
dbg.convert("RGB").resize((2000, int(2000 * H / W))).save(out.rsplit(".", 1)[0] + "_dbg.jpg", quality=85)
