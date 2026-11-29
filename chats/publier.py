"""Programme une video de chat sur TikTok via Zernio (upload direct, pas d'hebergement public).
Usage : python3 chats/publier.py video.mp4 "legende" [AAAA-MM-JJTHH:MM (heure de Paris) | maintenant]"""
import sys, os, json, urllib.request, datetime

KEY = os.environ["ZERNIO_API_KEY"]
TIKTOK = "6aef19cf4f6bb8199749fd84"  # @4_youchoose_4
video, legende = sys.argv[1], sys.argv[2]
quand = sys.argv[3] if len(sys.argv) > 3 else "maintenant"

def api(method, path, body=None):
    req = urllib.request.Request("https://zernio.com/api/v1" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"{}")

taille = os.path.getsize(video)
p = api("POST", "/media/presign", {"filename": os.path.basename(video), "contentType": "video/mp4", "size": taille})
put = urllib.request.Request(p["uploadUrl"], method="PUT", data=open(video, "rb").read(), headers={"Content-Type": "video/mp4"})
urllib.request.urlopen(put, timeout=300).read()
print("upload ok", p["publicUrl"])

corps = {"content": legende, "mediaItems": [{"type": "video", "url": p["publicUrl"]}],
         "platforms": [{"platform": "tiktok", "accountId": TIKTOK}],
         "tiktokSettings": {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True, "allow_duet": True,
                            "allow_stitch": True, "content_preview_confirmed": True, "express_consent_given": True,
                            "video_made_with_ai": True, "video_cover_timestamp_ms": 500}}
if quand == "maintenant":
    corps["publishNow"] = True
else:
    paris = datetime.datetime.fromisoformat(quand)
    decalage = 1 if paris.month in (1, 2, 3, 11, 12) or (paris.month == 10 and paris.day > 25) else 2  # approx. heure d'hiver
    utc = paris - datetime.timedelta(hours=decalage)
    corps["scheduledFor"] = utc.strftime("%Y-%m-%dT%H:%M:00.000Z")
r = api("POST", "/posts", corps)
post = r.get("post", r)
print("post", post.get("_id"), post.get("status"), corps.get("scheduledFor", "maintenant"))
