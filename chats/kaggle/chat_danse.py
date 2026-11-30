# Kaggle (GPU T4) : fait danser un chat realiste avec les mouvements d'une video.
# Wan 2.2 Animate 14B (GGUF Q4) via diffusers, mode "animate" (le chat garde SON decor).
# Parametres lus dans params.json (meme dossier) ou valeurs par defaut.
import os, sys, json, subprocess, time, glob, shutil, types
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

T0 = time.time()
import atexit
def _nettoyer():
    # les videos intermediaires montrent les danseurs : elles ne doivent jamais sortir de Kaggle
    for f in ["chat.mp4", "src_pose.mp4", "src_face.mp4", "src_mask.mp4"]:
        try: os.remove(f"/kaggle/working/{f}")
        except OSError: pass
atexit.register(_nettoyer)
OUT = "/kaggle/working"
WORK = "/tmp/w"
os.makedirs(WORK, exist_ok=True)
LOG = open(f"{OUT}/journal.txt", "a")

def log(*a):
    msg = f"[{int(time.time()-T0):5d}s] " + " ".join(str(x) for x in a)
    print(msg, flush=True); LOG.write(msg + "\n"); LOG.flush()

def sh(cmd):
    log("$", cmd)
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode:
        log("ERREUR", r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(r.returncode)
    return r.stdout

P = {
    "video": "https://huggingface.co/spaces/alexnasa/Wan2.2-Animate-ZEROGPU/resolve/main/examples/kat.mp4",
    "image": "https://huggingface.co/spaces/alexnasa/Wan2.2-Animate-ZEROGPU/resolve/main/examples/cat.png",
    "debut_s": 0.0, "duree_s": 4.0,
    "prompt": "a photorealistic orange tabby cat dancing on its hind legs, realistic fur, natural lighting, smooth motion",
    "steps": 20, "gguf": "Wan2.2-Animate-14B-Q4_K_S.gguf",
    "aire": [480, 832], "fps": 30, "seed": 42,
    # LoRA "lightx2v" : meme resultat en ~6 etapes au lieu de 20 (3x plus rapide)
    "lora": "", "lora_poids": 1.0,
    # "animate" = le chat dans le decor de sa photo ; "replace" = le chat remplace le danseur dans le decor d'origine
    "mode": "animate",
    "garder_son": False,           # True = garder la musique de la video d'origine
    "image_prompt": "",            # si rempli : photo du chat generee gratuitement (pollinations) au lieu de "image"

}
try:
    here = os.path.dirname(os.path.abspath(__file__))
except NameError:
    here = os.getcwd()
for cand in [os.path.join(here, "params.json"), "/kaggle/input/params.json"]:
    if os.path.exists(cand):
        P.update(json.load(open(cand))); break
P_JSON = os.environ.get("CHAT_PARAMS")
if P_JSON:
    P.update(json.loads(P_JSON))
log("params", json.dumps(P))

# ---------- 1. installation ----------
sh("nvidia-smi --query-gpu=name,memory.total --format=csv")
sh("pip install -q -U 'diffusers>=0.36' 'transformers>=4.57,<5' accelerate gguf 'huggingface_hub>=0.34' "
   "decord loguru onnxruntime-gpu moviepy imageio-ffmpeg ftfy sentencepiece easydict")
sh("pip uninstall -y -q torchao || true")  # torchao 0.10 de Kaggle bloque le chargement des LoRA
from huggingface_hub import hf_hub_download, snapshot_download

# ---------- 2. telechargements ----------
CLE = os.environ.get("CHAT_CLE", "")  # mot de passe des fichiers chiffres (.enc)
if P["video"].endswith(".enc"):
    # les videos de danse sont chiffrees dans le depot public (ce sont des videos d'autres personnes)
    sh(f"curl -sL -o {WORK}/src_full.enc '{P['video']}'")
    sh(f"openssl enc -d -aes-256-cbc -pbkdf2 -pass env:CHAT_CLE -in {WORK}/src_full.enc -out {WORK}/src_full.mp4")
else:
    sh(f"curl -sL -o {WORK}/src_full.mp4 '{P['video']}'")
if P.get("image_prompt"):
    import urllib.parse
    q = urllib.parse.quote(P["image_prompt"])
    sh(f"curl -sL -m 300 -o {WORK}/ref_img 'https://image.pollinations.ai/prompt/{q}?width=576&height=1088&nologo=true&seed={P['seed']}'")
else:
    sh(f"curl -sL -o {WORK}/ref_img '{P['image']}'")
sh(f"ffmpeg -v error -y -ss {P['debut_s']} -t {P['duree_s']} -i {WORK}/src_full.mp4 -an -r {P['fps']} {WORK}/src.mp4")
from PIL import Image
im = Image.open(f"{WORK}/ref_img").convert("RGB")
if P.get("image_prompt"):
    im = im.crop((0, 0, im.width, im.height - 64))  # retire le logo en bas
im.save(f"{WORK}/ref.png"); im.save(f"{OUT}/chat_photo.png")

sh(f"git clone -q --depth 1 https://github.com/Wan-Video/Wan2.2 {WORK}/Wan2.2")
ck = snapshot_download("Wan-AI/Wan2.2-Animate-14B", allow_patterns=["process_checkpoint/det/*", "process_checkpoint/pose2d/*"] + (["process_checkpoint/sam2/sam2_hiera_large.pt"] if P["mode"] == "replace" else []), local_dir=f"{WORK}/ck")
log("process_checkpoint ok")

# ---------- 3. pre-traitement (pose + visage) ----------
REPLACE = P["mode"] == "replace"
if REPLACE:
    # sam2 detoure le danseur pour ne remplacer que lui
    # installation "editable" comme le demande Wan : sinon les fichiers de config .yaml de sam2 manquent
    sh(f"git clone -q https://github.com/facebookresearch/sam2.git {WORK}/sam2 && cd {WORK}/sam2 && git checkout -q 0e78a118995e66bb27d78518c4bd9a3e95b4e266 "
       f"&& SAM2_BUILD_CUDA=0 pip install -q --no-build-isolation -e . && pip install -q hydra-core iopath")
    sys.path.insert(0, f"{WORK}/sam2")
    import importlib; importlib.invalidate_caches()
else:
    # sam2 n'est utile qu'en mode "remplacement" : on le remplace par un faux module.
    for name in ["sam2", "sam2.modeling", "sam2.modeling.sam", "sam2.modeling.sam.transformer"]:
        sys.modules[name] = types.ModuleType(name)
    fake = types.ModuleType("sam_utils"); fake.build_sam2_video_predictor = lambda *a, **k: None
    sys.modules["sam_utils"] = fake
sys.path.insert(0, f"{WORK}/Wan2.2/wan/modules/animate/preprocess")
from process_pipepline import ProcessPipeline
pp = ProcessPipeline(det_checkpoint_path=f"{WORK}/ck/process_checkpoint/det/yolov10m.onnx",
                     pose2d_checkpoint_path=f"{WORK}/ck/process_checkpoint/pose2d/vitpose_h_wholebody.onnx",
                     sam_checkpoint_path=(f"{WORK}/ck/process_checkpoint/sam2/sam2_hiera_large.pt" if REPLACE else None), flux_kontext_path=None)
pre = f"{WORK}/pre"; os.makedirs(pre, exist_ok=True)
pp(video_path=f"{WORK}/src.mp4", refer_image_path=f"{WORK}/ref.png", output_path=pre,
   resolution_area=P["aire"], fps=P["fps"], retarget_flag=False, use_flux=False, replace_flag=REPLACE)
log("pretraitement ok", os.listdir(pre))
if REPLACE and P.get("logos"):
    # la ou le pseudo TikTok a ete efface (trace floue), on demande au modele de redessiner le decor
    import imageio.v3 as iio, numpy as np
    m = iio.imread(f"{pre}/src_mask.mp4")
    n, mh, mw = m.shape[0], m.shape[1], m.shape[2]
    for t0, t1, fx, fy, fw, fh in P["logos"]:
        a, b = int(t0 * P["fps"]), min(n, int(t1 * P["fps"]) + 1)
        x0, y0 = max(0, int(fx * mw) - 4), max(0, int(fy * mh) - 4)
        x1, y1 = min(mw, int((fx + fw) * mw) + 4), min(mh, int((fy + fh) * mh) + 4)
        m[a:b, y0:y1, x0:x1] = 255
    iio.imwrite(f"{pre}/src_mask.mp4", m, fps=P["fps"], codec="libx264", quality=10)
    log("zones du pseudo ajoutees au masque", len(P["logos"]))
del pp
import gc, torch; gc.collect(); torch.cuda.empty_cache()

# ---------- 4. generation ----------
from diffusers import WanAnimatePipeline, WanAnimateTransformer3DModel, GGUFQuantizationConfig
from diffusers.utils import load_video, load_image, export_to_video
from transformers import UMT5EncoderModel, AutoTokenizer

REPO = "Wan-AI/Wan2.2-Animate-14B-Diffusers"
gg = hf_hub_download("QuantStack/Wan2.2-Animate-14B-GGUF", P["gguf"])
log("gguf telecharge")

# texte -> embeddings sur CPU en bf16 (le T5 deborde en fp16), puis on libere la memoire
tok = AutoTokenizer.from_pretrained(REPO, subfolder="tokenizer")
te = UMT5EncoderModel.from_pretrained(REPO, subfolder="text_encoder", torch_dtype=torch.bfloat16)
def enc(txt):
    t = tok([txt], padding="max_length", max_length=512, truncation=True, add_special_tokens=True, return_attention_mask=True, return_tensors="pt")
    with torch.no_grad():
        e = te(t.input_ids, t.attention_mask).last_hidden_state
    n = int(t.attention_mask.sum())
    e = e[:, :n]
    e = torch.cat([e, e.new_zeros(1, 512 - n, e.shape[-1])], dim=1)
    return e.to(torch.float16)
pe = enc(P["prompt"])
del te; gc.collect()
log("texte encode")

dt = torch.float16
tr = WanAnimateTransformer3DModel.from_single_file(gg, quantization_config=GGUFQuantizationConfig(compute_dtype=dt),
                                                   config=REPO, subfolder="transformer", torch_dtype=dt)
pipe = WanAnimatePipeline.from_pretrained(REPO, transformer=tr, text_encoder=None, torch_dtype=dt)
pipe.vae.to(torch.float32)
loras = [["Kijai/WanVideo_comfy", P["lora"], P["lora_poids"]]] if P.get("lora") else []
loras += P.get("loras_extra", [])  # ex. LoRA "relight" : le chat prend la lumiere de la piece
noms, poids = [], []
for k, (repo, fichier, w_) in enumerate(loras):
    try:
        lp = hf_hub_download(repo, fichier)
        pipe.load_lora_weights(lp, adapter_name=f"l{k}")
        noms.append(f"l{k}"); poids.append(w_)
        log("LoRA chargee", fichier, w_)
    except Exception as e:
        log("LoRA impossible :", fichier, repr(e)[:400])
        if k == 0:
            P["steps"] = max(P["steps"], 12)
if noms:
    pipe.set_adapters(noms, poids)
# Le modele (10,6 Go) + les calculs ne tiennent pas dans les 15 Go du T4 :
# les poids restent en memoire normale et passent sur le GPU bloc par bloc.
tr.enable_group_offload(onload_device=torch.device("cuda"), offload_device=torch.device("cpu"),
                        offload_type="block_level", num_blocks_per_group=2, use_stream=True)
pipe.image_encoder.to("cuda"); pipe.vae.to("cuda")
try: pipe.vae.enable_tiling()
except Exception as e: log("tiling vae indisponible", e)
log("pipeline charge")

pose = load_video(f"{pre}/src_pose.mp4"); face = load_video(f"{pre}/src_face.mp4")
extra = {}
if REPLACE:
    extra = dict(background_video=load_video(f"{pre}/src_bg.mp4"), mask_video=load_video(f"{pre}/src_mask.mp4"))
ref = load_image(f"{WORK}/ref.png")
h, w = pose[0].height, pose[0].width
log("frames", len(pose), "taille", w, h, "memoire GPU", torch.cuda.memory_allocated()//2**20, "Mo")
seg = 77
def cb(p, i, t, kw):
    log(f"etape {i+1}"); return kw
# Au-dela d'environ 300 images, la memoire du T4 deborde (tout le decor + le resultat restent sur le GPU) :
# on decoupe la video en morceaux egaux d'au plus 280 images et on les recolle.
import numpy as np
n = len(pose)
nb = max(1, -(-n // 280))
taille = -(-n // nb)
morceaux = []
for k in range(nb):
    a, b = k * taille, min(n, (k + 1) * taille)
    log(f"morceau {k+1}/{nb} : images {a} a {b}")
    ex = {key: v[a:b] for key, v in extra.items()}
    o = pipe(image=ref, pose_video=pose[a:b], face_video=face[a:b], prompt_embeds=pe, height=h, width=w,
             segment_frame_length=seg, num_inference_steps=P["steps"], mode=P["mode"], **ex, guidance_scale=1.0,
             generator=torch.Generator("cpu").manual_seed(P["seed"]), callback_on_step_end=cb, output_type="np").frames[0]
    morceaux.append(np.asarray(o)[: b - a])
    del o; gc.collect(); torch.cuda.empty_cache()
out = np.concatenate(morceaux, axis=0)
export_to_video(out, f"{WORK}/chat_brut.mp4", fps=P["fps"])
if P.get("garder_son"):
    sh(f"ffmpeg -v error -y -i {WORK}/chat_brut.mp4 -ss {P['debut_s']} -t {P['duree_s']} -i {WORK}/src_full.mp4 "
       f"-map 0:v -map 1:a? -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -b:a 192k -shortest {OUT}/chat.mp4")
else:
    sh(f"ffmpeg -v error -y -i {WORK}/chat_brut.mp4 -c:v libx264 -pix_fmt yuv420p -crf 18 {OUT}/chat.mp4")
if CLE:
    # le resultat montre le decor d'origine : on le chiffre aussi avant qu'il passe par le depot public
    sh(f"openssl enc -aes-256-cbc -pbkdf2 -pass env:CHAT_CLE -in {OUT}/chat.mp4 -out {OUT}/chat.mp4.enc")
    for f in ["chat.mp4", "src_pose.mp4", "src_face.mp4", "src_mask.mp4"]:
        if os.path.exists(f"{OUT}/{f}"): os.remove(f"{OUT}/{f}")
log("FINI", f"{(time.time()-T0)/60:.1f} min")
