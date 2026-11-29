# Lance chat_danse.py sur Kaggle (GPU T4), attend la fin et recupere les fichiers.
# Usage (GitHub Actions) : python chats/kaggle/orchestre.py  ->  ecrit dans sortie/
import os, json, time, shutil, sys
from kaggle.api.kaggle_api_extended import KaggleApi

ICI = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(ICI, "lancer.json")))
SORTIE = os.path.abspath("sortie"); os.makedirs(SORTIE, exist_ok=True)
J = open(os.path.join(SORTIE, "orchestre.txt"), "a")
def log(*a):
    m = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a); print(m, flush=True); J.write(m + "\n"); J.flush()

api = KaggleApi()
for essai in range(6):  # Kaggle refuse parfois la cle quelques minutes : on reessaie
    try:
        api.authenticate(); break
    except (SystemExit, Exception) as e:
        log("connexion Kaggle ratee, nouvel essai dans 60 s", type(e).__name__); time.sleep(60)
else:
    sys.exit(1)
user = api.config_values.get("username")
log("compte kaggle:", user)
slug = L.get("slug", "chat-danse")
for vieux in L.get("supprimer", []):  # programme bloque en file d'attente : on le supprime (ca l'annule)
    try:
        api.kernels_delete(vieux, no_confirm=True); log("supprime:", vieux)
    except Exception as e:
        log("suppression impossible:", vieux, repr(e)[:200])
ref = f"{user}/{slug}"

d = "/tmp/kernel"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
code = open(os.path.join(ICI, "chat_danse.py")).read()
import hashlib
cle = hashlib.sha256(("chats:" + os.environ.get("KAGGLE_API_TOKEN", "")).encode()).hexdigest()
entete = ("import os, json\nos.environ['CHAT_PARAMS'] = " + repr(json.dumps(L.get("params", {}))) + "\n"
          + "os.environ['CHAT_CLE'] = " + repr(cle) + "\n")
open(f"{d}/chat_danse.py", "w").write(entete + code)
json.dump({"id": ref, "title": slug, "code_file": "chat_danse.py", "language": "python", "kernel_type": "script",
           "is_private": True, "enable_gpu": True, "enable_internet": True, 
           "dataset_sources": [], "competition_sources": [], "kernel_sources": []}, open(f"{d}/kernel-metadata.json", "w"))

if L.get("recuperer"):
    # le programme tourne deja sur Kaggle : on attend seulement la fin et on recupere le resultat
    class R: error = None; url = "(recuperation seulement)"
    r = R()
else:
    r = api.kernels_push(d, timeout=str(6 * 3600))
log("push:", getattr(r, "url", r), getattr(r, "error", ""))
if getattr(r, "error", None):
    sys.exit(1)

time.sleep(60)
debut = time.time(); etat = "?"
while time.time() - debut < 5.6 * 3600:
    try:
        s = api.kernels_status(ref)
        etat = str(getattr(s, "status", s)).lower()
        msg = getattr(s, "failure_message", "") or ""
    except Exception as e:
        etat, msg = "erreur-statut", str(e)
    log("statut:", etat, msg)
    if any(k in etat for k in ["complete", "error", "cancel"]):
        break
    time.sleep(120)

try:
    api.kernels_output(ref, SORTIE, force=True, quiet=False)
except Exception as e:
    log("sortie impossible:", e)
log("fichiers:", os.listdir(SORTIE))
log("FIN statut:", etat)
