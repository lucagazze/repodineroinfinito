#!/usr/bin/env python3
"""Sube tres reels in-format y los carga en las campanias de Physics UK y ZA.

QUE SON ESTOS TRES. El formato de reel quedo fijado el 22/10/2026 (dibujo
vectorial que lleva el contenido + muniaco chico que lleva la emocion, 20-30 s).
El lote del 24/10 es el que nacio con esa norma, y de ese lote estos tres son
los que la cumplen entera, medido frame a frame:

  reel-resonance.mp4  25,8 s  el reel del puente -- el origen del formato
  hooke.mp4           23,4 s  el que Bruno seniolo como referencia
  reel-spin.mp4       27,1 s  diagrama + muniaco, cierra en el abanico

Los tres son 1080x1920 y cierran mostrando producto con el dominio.

SE SUBEN DE NUEVO AUNQUE `reel-resonance` YA ESTE EN META. El que esta subido
mide 24,149 s y es del 8/10; el fichero actual mide 25,8 s. Son renders
distintos, y usar el viejo seria anunciar algo que ya no es lo que hay.

EL CREATIVO COPIA AL QUE VENDE, no inventa nada: los cuatro anuncios con
compras no llevan ni titulo ni texto -- solo video, boton SHOP_NOW a
physicsstudylab.com, y TODA la automatizacion creativa de Meta en OPT_OUT.
Meta reescribe copy y recorta video si uno la deja; aqui no se la deja.

NO SE PUEDE FIJAR LA CUENTA DE INSTAGRAM DESDE AQUI. El token solo tiene
`ads_management` y Meta rechaza `instagram_user_id` (la cuenta publicitaria no
tiene acceso a esa cuenta de Instagram; la pagina pertenece al portfolio
`algoritmia_desarrollos`). Se arregla despues en la interfaz, que SI puede, y
acepta varios anuncios de una:

  adsmanager.facebook.com/adsmanager/manage/ads/edit/standalone
    ?act=4624146111239384&business_id=415991975921635&selected_ad_ids=ID1,ID2,...
  -> Identidad -> Perfil de Instagram -> studylab.ok -> Publicar

TODO NACE PAUSADO. El interruptor lo da Bruno.

  python3 subir-reels-physics.py --ver   -> no sube ni crea nada
  python3 subir-reels-physics.py         -> sube y carga
"""
import argparse, importlib.util, json, mimetypes, pathlib, sys, time, uuid
import urllib.error, urllib.parse, urllib.request

RAIZ = pathlib.Path(__file__).parent
VIDEOS = pathlib.Path.home() / "Documents/physicstudylab-videos/out"
GRAPH = "v21.0"
ACT = "act_4624146111239384"
PAGINA = "1286877647842413"
DESTINO = "https://www.physicsstudylab.com/"

REELS = [
    ("Reel - RESONANCE (el puente)", "reel-resonance.mp4"),
    ("Reel - HOOKE (el limite elastico)", "hooke.mp4"),
    ("Reel - SPIN (momento angular)", "reel-spin.mp4"),
]

# Subidos y procesados el 5/11/2026. Se reusan para no dejar duplicados en la
# cuenta: la primera corrida subio los tres bien y fallo despues, al crear el
# creativo, asi que volver a subirlos solo ensuciaria la biblioteca.
YA_SUBIDOS = {
    "reel-resonance.mp4": "1623902355296743",
    "hooke.mp4":          "1884454906053824",
    "reel-spin.mp4":      "1668092491642509",
}

CAMPANIAS = {
    "UK | CBO | Physics Study Lab | 2026-11": "120248312179620519",
    "ZA | CBO | Physics Study Lab | 2026-11": "120248312188460519",
}

# Lo mismo que traen los anuncios que venden. Si Meta aniade una «mejora»
# nueva, por defecto entra activada; esta lista es la que la mantiene fuera.
#
# SIN `standard_enhancements`: medido el 5/11/2026, Meta lo rechaza con «La
# opcion para incluir el campo de mejoras estandar esta obsoleta. Define
# funciones individuales en su lugar». Era el paraguas que agrupaba a las
# demas; ahora cada una se declara sola, que es justo lo que hace esta lista.
SIN_AUTOMATISMOS = {"creative_features_spec": {k: {"enroll_status": "OPT_OUT"} for k in (
    "adapt_to_placement", "add_text_overlay", "ads_with_benefits",
    "advantage_plus_creative", "audio", "carousel_to_video", "creative_stickers",
    "cv_transformation", "description_automation", "image_brightness_and_contrast",
    "image_templates", "inline_comment", "media_type_automation",
    "product_extensions", "profile_card",
    "text_optimizations", "video_auto_crop", "video_filtering",
)}}

spec = importlib.util.spec_from_file_location("p", RAIZ / "crear-pixel-107.py")
mod = importlib.util.module_from_spec(spec)
_argv = sys.argv[:]; sys.argv = ["x", "--ver"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _argv
TOKEN = mod.descifrar(mod.supabase(
    "GET", "app_settings?key=eq.meta_connection&select=value")[0]["value"]["token_enc"])


def meta(metodo, ruta, params=None):
    p = dict(params or {}); p["access_token"] = TOKEN
    url = f"https://graph.facebook.com/{GRAPH}/{ruta}"
    req = (urllib.request.Request(url + "?" + urllib.parse.urlencode(p)) if metodo == "GET"
           else urllib.request.Request(url, data=urllib.parse.urlencode(p).encode(),
                                       method=metodo))
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return True, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        crudo = e.read().decode(errors="replace")
        try:
            err = json.loads(crudo).get("error", {})
            return False, f"{err.get('message','')} {err.get('error_user_msg','')}".strip()[:300]
        except Exception:
            return False, f"HTTP {e.code} — {crudo[:260]}"


def subir_video(ruta, titulo):
    """multipart a mano: urllib no trae multipart y no quiero una dependencia."""
    lim = "----" + uuid.uuid4().hex
    datos = ruta.read_bytes()
    tipo = mimetypes.guess_type(ruta.name)[0] or "video/mp4"
    partes = []
    for k, v in (("access_token", TOKEN), ("title", titulo), ("name", titulo)):
        partes.append(f"--{lim}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    partes.append((f"--{lim}\r\nContent-Disposition: form-data; name=\"source\"; "
                   f"filename=\"{ruta.name}\"\r\nContent-Type: {tipo}\r\n\r\n").encode())
    partes.append(datos); partes.append(f"\r\n--{lim}--\r\n".encode())
    cuerpo = b"".join(partes)
    req = urllib.request.Request(
        f"https://graph-video.facebook.com/{GRAPH}/{ACT}/advideos", data=cuerpo,
        headers={"Content-Type": f"multipart/form-data; boundary={lim}",
                 "Content-Length": str(len(cuerpo))}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return True, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return False, e.read().decode(errors="replace")[:300]


def esperar(vid, minutos=10):
    """Un video recien subido no sirve para un anuncio hasta que Meta lo
    procesa. Crear el creativo antes da «video is still being processed»."""
    hasta = time.time() + minutos * 60
    while time.time() < hasta:
        ok, d = meta("GET", vid, {"fields": "status"})
        est = (d.get("status") or {}).get("video_status") if ok else None
        if est == "ready": return True, "ready"
        if est == "error": return False, json.dumps(d.get("status"))[:200]
        time.sleep(12)
    return False, "no termino de procesarse en %d min" % minutos


def miniatura(vid):
    """La que Meta marca como preferida. Sin miniatura el anuncio queda con un
    fotograma al azar, que en estos reels suele caer en una transicion."""
    ok, d = meta("GET", f"{vid}/thumbnails", {"fields": "uri,is_preferred"})
    if not ok or not d.get("data"): return None
    pref = [t for t in d["data"] if t.get("is_preferred")]
    return (pref or d["data"])[0]["uri"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ver", action="store_true")
    g = ap.parse_args()

    faltan = [f for _, f in REELS if not (VIDEOS / f).exists()]
    if faltan: sys.exit(f"\n  no encuentro estos ficheros en {VIDEOS}: {faltan}\n")

    conjuntos = {}
    for nom, cid in CAMPANIAS.items():
        ok, d = meta("GET", f"{cid}/adsets", {"fields": "id,name", "limit": 5})
        if not ok or not d.get("data"):
            sys.exit(f"  no pude leer el conjunto de «{nom}»: {d}")
        conjuntos[nom] = d["data"][0]["id"]
        print(f"  {nom}\n      conjunto {d['data'][0]['id']}")

    if g.ver:
        print(f"\n  --ver: subiria {len(REELS)} videos y creria "
              f"{len(REELS)*len(CAMPANIAS)} anuncios PAUSADOS. No se toco nada.\n")
        return

    creados = []
    for titulo, fichero in REELS:
        ruta = VIDEOS / fichero
        if fichero in YA_SUBIDOS:
            vid = YA_SUBIDOS[fichero]
            print(f"\n  {fichero}: ya subido, reuso el video {vid}")
        else:
            print(f"\n  subiendo {fichero} ({ruta.stat().st_size/1e6:.1f} MB)...")
            ok, d = subir_video(ruta, titulo)
            if not ok: print(f"    FALLO al subir: {d}"); continue
            vid = d["id"]; print(f"    video {vid} — esperando a que Meta lo procese")
        ok, est = esperar(vid)
        if not ok: print(f"    FALLO el procesado: {est}"); continue
        thumb = miniatura(vid)
        print(f"    listo. miniatura: {'si' if thumb else 'NO (queda un frame al azar)'}")

        video_data = {"video_id": vid,
                      "call_to_action": {"type": "SHOP_NOW", "value": {"link": DESTINO}}}
        if thumb: video_data["image_url"] = thumb

        for nom, aid in conjuntos.items():
            ok, c = meta("POST", f"{ACT}/adcreatives", {
                "name": f"{titulo} | creativo",
                "object_story_spec": json.dumps({"page_id": PAGINA, "video_data": video_data}),
                "degrees_of_freedom_spec": json.dumps(SIN_AUTOMATISMOS),
            })
            if not ok: print(f"      FALLO creativo ({nom[:2]}): {c}"); continue
            ok, r = meta("POST", f"{ACT}/ads", {
                "name": titulo, "adset_id": aid, "status": "PAUSED",
                "creative": json.dumps({"creative_id": c["id"]}),
            })
            if ok: creados.append(r["id"]); print(f"      OK  {nom[:2]}  anuncio {r['id']}")
            else:  print(f"      FALLO anuncio ({nom[:2]}): {r}")

    print(f"\n  {len(creados)} anuncios creados, todos PAUSADOS.")
    if creados:
        print("\n  Falta fijarles la cuenta de Instagram, que solo se puede por interfaz."
              "\n  Abrir esto, Identidad -> Perfil de Instagram -> studylab.ok -> Publicar:\n")
        print("  https://adsmanager.facebook.com/adsmanager/manage/ads/edit/standalone"
              f"?act={ACT.replace('act_','')}&business_id=415991975921635"
              f"&selected_ad_ids={','.join(creados)}\n")


if __name__ == "__main__":
    main()
