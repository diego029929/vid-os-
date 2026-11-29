"""Voix off : synthèse vocale française + effet mégaphone.

Moteur principal : Piper (voix neuronale gratuite, modèle téléchargé par
engine/get_voice.sh dans assets/voices/). Secours : eSpeak NG (plus
robotique), utilisé seulement si le modèle Piper est absent.
"""
import ctypes
import json
import os
import re
import subprocess
import wave
import zlib

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "engine", "voice_config.json")) as _fh:
    CONFIG = json.load(_fh)
# VOICE / VOICE_PITCH en variables d'environnement permettent de comparer des voix
VOICE = os.environ.get("VOICE", CONFIG["voice"])
PITCH = float(os.environ.get("VOICE_PITCH", CONFIG.get("pitch", 1.0)))
SPEED = float(CONFIG.get("speed", 1.0))
SPEAKER = os.environ.get("VOICE_SPEAKER", CONFIG.get("speaker"))
SPEAKER = int(SPEAKER) if SPEAKER not in (None, "") else None
# effet : "megaphone" (défaut), "leger" (voix naturelle, juste un peu de présence) ou "aucun"
FX = os.environ.get("VOICE_FX", CONFIG.get("effect", "megaphone"))
# débit de lecture de Piper (> 1 = plus lent, plus posé) et expressivité
LENGTH = float(os.environ.get("VOICE_LENGTH", CONFIG.get("length", 1.0)))
EXPRESS = float(os.environ.get("VOICE_EXPRESS", CONFIG.get("expressivity", 0.667)))
# accélère chaque réplique sans changer la hauteur (1.2 = 20 % plus rapide)
TEMPO = float(os.environ.get("VOICE_TEMPO", CONFIG.get("tempo", 1.0)))
# "serré" : chaque plan dure juste le temps de la réplique, pour que ça s'enchaîne
TIGHT = os.environ.get("VOICE_TIGHT", str(CONFIG.get("tight", False))).lower() in ("1", "true", "oui")
RHYTHM = float(os.environ.get("VOICE_RHYTHM", CONFIG.get("rhythm", 0.8)))
MODEL = os.path.join(ROOT, "assets", "voices", VOICE + ".onnx")
SR = 44100

# voix plus grave : on baisse la hauteur sans changer le débit (pitch < 1)
DEEPEN = f"asetrate={SR}*{PITCH},aresample={SR},atempo={1 / PITCH * SPEED:.4f},"
# effet mégaphone léger : on garde les graves pour une voix profonde,
# saturation douce et petit écho
MEGAPHONE = (DEEPEN + "highpass=f=160,lowpass=f=4200,bass=g=4:f=140,volume=5dB,"
             "asoftclip=type=tanh,aecho=0.8:0.45:22:0.18,volume=-3dB")
LIGHT = DEEPEN + "highpass=f=70,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,volume=2dB"
NONE = DEEPEN + "anull"
# narrateur de film : graves renforcés, voix bien en avant, réverbération de grande salle vide
CINEMA = (DEEPEN + "highpass=f=60,bass=g=5:f=110,equalizer=f=3000:t=q:w=1:g=2,"
          "acompressor=threshold=-20dB:ratio=4:attack=5:release=120,"
          "aecho=0.8:0.6:60|130|240:0.22|0.14|0.08,volume=2dB")
# même voix de film, mais sans écho (choix de Fio, 03/11)
CINEMA_SEC = (DEEPEN + "highpass=f=60,bass=g=5:f=110,equalizer=f=3000:t=q:w=1:g=2,"
              "acompressor=threshold=-20dB:ratio=4:attack=5:release=120,volume=2dB")
# message radio d'un survivant : bande étroite, légère saturation, souffle
RADIO = (DEEPEN + "highpass=f=300,lowpass=f=3400,acompressor=threshold=-22dB:ratio=6,"
         "asoftclip=type=tanh,volume=3dB")
# radio douce : couleur radio sans écraser la voix, petite pièce autour
RADIO_SOFT = (DEEPEN + "highpass=f=180,lowpass=f=5200,equalizer=f=1800:t=q:w=1.2:g=3,"
              "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150,"
              "aecho=0.8:0.5:18:0.08,volume=3dB")


_U = "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split()
_D = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante", 8: "quatre-vingt"}


def nombre(n):
    """Nombre entier en toutes lettres (0 à 999), en français. La voix lit mal les chiffres (« 7 »)."""
    if n < 17:
        return _U[n]
    if n < 20:
        return "dix-" + _U[n - 10]
    if n < 100:
        d, u = divmod(n, 10)
        if d in (7, 9):
            base = _D[6 if d == 7 else 8]
            r = n - (60 if d == 7 else 80)
            return base + ("-et-" if r == 11 and d == 7 else "-") + nombre(r)
        word = _D[d]
        if u == 0:
            return word + ("s" if d == 8 else "")
        return word + ("-et-" if u == 1 and d != 8 else "-") + _U[u]
    if n < 1000:
        c, r = divmod(n, 100)
        head = "cent" if c == 1 else _U[c] + " cent" + ("s" if r == 0 else "")
        return head + ("" if r == 0 else " " + nombre(r))
    return str(n)


def clean(text):
    """Texte affiché → texte à lire."""
    t = text.replace("*", "").replace("«", "").replace("»", "")
    t = re.sub(r"N°\s*(\d+)", r"numéro \1", t)
    # heures : « 6 H 12 » → « 6 heures 12 », « 1 H » → « une heure »
    t = re.sub(r"\b1\s*[hH]\s*(\d{2})\b", r"une heure \1", t)
    t = re.sub(r"\b(\d{1,2})\s*[hH]\s*(\d{2})\b", r"\1 heures \2", t)
    t = re.sub(r"\b1\s*[hH]\b", "une heure", t)
    t = re.sub(r"\b(\d{1,2})\s*[hH]\b", r"\1 heures", t)
    t = re.sub(r"(\d)\s*%", r"\1 pour cent", t)
    t = re.sub(r"\b(\d+)\s*km\b", r"\1 kilomètres", t, flags=re.I)
    t = re.sub(r"\b(\d+)\s*m\b", r"\1 mètres", t)
    t = re.sub(r"\b1 (heure|minute|seconde|nuit|semaine)\b", r"une \1", t)
    t = re.sub(r"\d{1,3}", lambda m: nombre(int(m.group())), t)
    t = t.replace("...", ",").replace("…", ",")
    t = re.sub(r"\s+", " ", t).strip(" :")
    return t.lower().capitalize()


_piper = None


def _synth_piper(text):
    global _piper
    from piper import PiperVoice
    if _piper is None:
        _piper = PiperVoice.load(MODEL)
    from piper import SynthesisConfig
    cfg = SynthesisConfig(speaker_id=SPEAKER, length_scale=LENGTH, noise_scale=EXPRESS, noise_w_scale=RHYTHM)
    chunks = [c.audio_int16_array for c in _piper.synthesize(text, syn_config=cfg)]
    audio = np.concatenate(chunks).astype(np.float32) / 32768
    return audio, _piper.config.sample_rate


_pocket = None
POCKET_VOICE = os.environ.get("POCKET_VOICE", CONFIG.get("pocket_voice", "estelle"))


def _synth_pocket(text):
    """Kyutai Pocket TTS (gratuit, local, CPU, voix française native « estelle »). Choix du 22/11."""
    global _pocket
    from pocket_tts import TTSModel
    if _pocket is None:
        model = TTSModel.load_model(language="french")
        _pocket = (model, model.get_state_for_audio_prompt(POCKET_VOICE))
    model, state = _pocket
    audio = model.generate_audio(state, text).float().numpy().reshape(-1)
    return audio.astype(np.float32), model.sample_rate


_cb = None
RETRY = 0  # change le tirage aléatoire quand une réplique sort bégayée
# Chatterbox : voix neuronale récente, bien plus naturelle (≈ 8x plus lent que le temps réel sur CPU).
# Elle copie le timbre d'un court enregistrement de référence.
CB_REF = os.path.join(ROOT, "assets", "ref", os.environ.get("VOICE_REF", CONFIG.get("reference", "ref-pierre.wav")))
CB_EXAG = float(os.environ.get("VOICE_EXAG", CONFIG.get("exaggeration", 0.6)))
CB_CFG = float(os.environ.get("VOICE_CFG", CONFIG.get("cfg", 0.4)))


def _synth_chatterbox(text):
    global _cb
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    if _cb is None:
        _cb = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    torch.manual_seed(zlib.crc32(text.encode()) + 7919 * RETRY)
    w = _cb.generate(text, language_id="fr", audio_prompt_path=CB_REF,
                     exaggeration=CB_EXAG, cfg_weight=CB_CFG)
    return w.squeeze(0).numpy().astype(np.float32), _cb.sr


# Parler-TTS : voix décrite en texte (voix « 2 » choisie par Fio le 04/11)
PARLER_DESC = os.environ.get("VOICE_DESC", CONFIG.get("description", ""))
PARLER_SEED = int(os.environ.get("VOICE_SEED", CONFIG.get("seed", 1)))
PARLER_PY = os.environ.get("PARLER_PY", CONFIG.get("parler_python", "/tmp/parler-venv/bin/python"))
_parler = None


def _synth_parler(text):
    global _parler
    import tempfile
    if _parler is None:
        _parler = subprocess.Popen([PARLER_PY, os.path.join(ROOT, "engine", "parler_server.py")],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        if _parler.stdout.readline().strip() != "pret":
            raise RuntimeError("Parler-TTS n'a pas démarré (lancer engine/setup_parler.sh)")
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "a.wav")
        # même tirage pour chaque réplique = même voix ; RETRY change le tirage si la réplique est ratée
        _parler.stdin.write(json.dumps({"text": text, "desc": PARLER_DESC, "seed": PARLER_SEED + 7919 * RETRY, "out": out}) + "\n")
        _parler.stdin.flush()
        if _parler.stdout.readline().strip() != "ok":
            raise RuntimeError("Parler-TTS a échoué")
        import soundfile as sf
        audio, rate = sf.read(out, dtype="float32")
        return audio, rate


_espeak = None


def _synth_espeak(text):
    global _espeak
    import espeakng_loader as el
    if _espeak is None:
        lib = ctypes.CDLL(el.get_library_path())
        rate = lib.espeak_Initialize(1, 0, el.get_data_path().encode(), 0)
        lib.espeak_SetVoiceByName(b"fr")
        lib.espeak_SetParameter(1, 150, 0)  # vitesse
        lib.espeak_SetParameter(3, 45, 0)   # hauteur
        buf = []
        CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)

        def cb(wav, n, ev):
            if n > 0:
                buf.append(np.ctypeslib.as_array(wav, (n,)).copy())
            return 0
        cbf = CB(cb)
        lib.espeak_SetSynthCallback(cbf)
        _espeak = (lib, rate, buf, cbf)
    lib, rate, buf, _ = _espeak
    buf.clear()
    data = text.encode("utf-8") + b"\0"
    lib.espeak_Synth(data, len(data), 0, 0, 0, 1, None, None)
    lib.espeak_Synchronize()
    audio = np.concatenate(buf).astype(np.float32) / 32768 if buf else np.zeros(1, np.float32)
    return audio, rate


def engine_name():
    if VOICE in ("chatterbox", "parler", "pocket"):
        return VOICE
    return "piper" if os.path.exists(MODEL) else "espeak"


def _cache_path(text):
    # 29/11 : VOICE_CACHE=<dossier> garde chaque phrase déjà générée (même texte, retry, voix, réglages)
    # → le pré-contrôle Whisper phrase par phrase et le rendu final utilisent exactement le même audio
    d = os.environ.get("VOICE_CACHE")
    if not d:
        return None
    import hashlib
    key = "|".join(map(str, (engine_name(), text, RETRY, os.path.basename(CB_REF), CB_EXAG, CB_CFG, TEMPO)))
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, hashlib.sha1(key.encode()).hexdigest() + ".npy")


def synth(text):
    """Renvoie l'audio (float32, 44,1 kHz) de la phrase."""
    cp = _cache_path(text)
    if cp and os.path.exists(cp):
        return np.load(cp)
    audio = _synth_raw(text)
    if cp:
        np.save(cp, audio)
    return audio


def _synth_raw(text):
    audio, rate = {"chatterbox": _synth_chatterbox, "parler": _synth_parler, "piper": _synth_piper, "pocket": _synth_pocket}.get(engine_name(), _synth_espeak)(clean(text))
    if rate != SR:
        x = np.linspace(0, len(audio) - 1, int(len(audio) * SR / rate))
        audio = np.interp(x, np.arange(len(audio)), audio).astype(np.float32)
    # retire les silences au début et à la fin
    idx = np.where(np.abs(audio) > 0.01)[0]
    if len(idx):
        audio = audio[max(0, idx[0] - 200): idx[-1] + 1200]
    if TEMPO != 1.0:
        audio = _tempo(audio, TEMPO)
    return audio


def _tempo(audio, factor):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "a.wav"), os.path.join(d, "b.wav")
        write_wav(src, audio)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-af", f"atempo={factor:.3f}", dst], check=True)
        with wave.open(dst) as wf:
            return np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768


def megaphone(track, tmpdir):
    """Applique l'effet mégaphone à une piste mono float32."""
    src = os.path.join(tmpdir, "voice_raw.wav")
    dst = os.path.join(tmpdir, "voice_fx.wav")
    write_wav(src, track)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-af", {"leger": LIGHT, "aucun": NONE, "cinema": CINEMA, "cinema_sec": CINEMA_SEC, "radio": RADIO, "radio_douce": RADIO_SOFT}.get(FX, MEGAPHONE), "-ar", str(SR), "-ac", "1", dst], check=True)
    with wave.open(dst) as wf:
        out = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    res = np.zeros_like(track)
    res[: min(len(res), len(out))] = out[: len(res)]
    return res


def write_wav(path, track):
    pcm = (np.clip(track, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
