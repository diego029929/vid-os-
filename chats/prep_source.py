"""Prepare une video TikTok enregistree : coupe l'ecran de fin TikTok et efface le logo + pseudo.
Usage : python3 chats/prep_source.py entree.mp4 sortie.mp4
TikTok met son logo a gauche (milieu) les ~5 premieres secondes, puis a droite (en bas).
On trouve le moment du changement, puis la boite exacte du texte (pixels blancs immobiles)
dans chaque phase, et on l'efface avec delogo pendant cette phase seulement."""
import sys, re, subprocess, json, numpy as np

src, dst = sys.argv[1], sys.argv[2]
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                   "stream=width,height:format=duration", "-of", "json", src], capture_output=True, text=True).stdout)
W, H = info["streams"][0]["width"], info["streams"][0]["height"]
dur = float(info["format"]["duration"])
sx, sy = W / 576, H / 1024

bd = subprocess.run(["ffmpeg", "-i", src, "-vf", "blackdetect=d=0.3:pix_th=0.12:pic_th=0.80", "-an", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
m = re.findall(r"black_start:([0-9.]+)", bd)
fin = float(m[0]) - 0.1 if m and float(m[0]) > 3 else dur

FPS = 10
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-t", f"{fin:.2f}", "-vf", f"fps={FPS}", "-f", "rawvideo",
                      "-pix_fmt", "gray", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
blanc = fr > 225
Z = {"G": (int(440 * sy), int(570 * sy), 0, int(200 * sx)), "D": (int(680 * sy), int(900 * sy), int(380 * sx), W)}

def zone(z):
    y0, y1, x0, x1 = Z[z]; return blanc[:, y0:y1, x0:x1]
g = zone("G").mean(axis=(1, 2))
ref = np.median(g[:FPS * 2]) if len(g) > FPS * 2 else g.max()
bascule = next((i for i in range(len(g)) if g[i] < 0.25 * ref), len(g)) if ref > 0.01 else 0

def boite(z, a, b):
    if b - a < 3: return None
    y0, y1, x0, x1 = Z[z]
    st = zone(z)[a:b].mean(axis=0) >= 0.85
    ys, xs = np.nonzero(st)
    if len(ys) < 30: return None
    x, y = x0 + xs.min() - 8, y0 + ys.min() - 8
    w, h = xs.max() - xs.min() + 16, ys.max() - ys.min() + 16
    x, y = max(1, int(x)), max(1, int(y))
    return x, y, int(min(w, W - x - 1)), int(min(h, H - y - 1))

filtres, logs = [], []
for z, a, b in [("G", 0, bascule), ("D", bascule, len(fr))]:
    bx = boite(z, a, b)
    if bx:
        t0, t1 = max(0, a / FPS - 0.2), b / FPS + 0.2
        filtres.append(f"delogo=x={bx[0]}:y={bx[1]}:w={bx[2]}:h={bx[3]}:enable='between(t,{t0:.2f},{t1:.2f})'")
        logs.append((z, round(t0, 1), round(t1, 1), bx))
print("fin", round(fin, 2), "logos", logs)
# boites a faire redessiner par le modele (mode remplacement) : [debut, fin, x, y, l, h] en fraction de l'image
json.dump({"logos": [[t0, t1, bx[0] / W, bx[1] / H, bx[2] / W, bx[3] / H] for _, t0, t1, bx in logs]},
          open(dst + ".json", "w"))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-t", f"{fin:.2f}", "-vf", ",".join(filtres) or "null",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", dst], check=True)
