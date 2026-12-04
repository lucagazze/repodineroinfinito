#!/usr/bin/env python3
"""Sube `maths-5` PAUSADO al conjunto que ya corre. No prende nada.

QUE HACE: sube el video, arma el creativo y crea el anuncio con status PAUSED
dentro del conjunto `Maths | Broad UK & USA` (120248252989660519), que es el
mismo donde corre `08-reel1-libro-ad`. No toca la campania, ni el presupuesto,
ni el conjunto, ni los anuncios que ya estan.

POR QUE PAUSADO Y EN EL MISMO CONJUNTO. El CBO reparte DENTRO del conjunto: un
suplente en otro conjunto competiria por presupuesto en vez de suplir. Y entra
pausado porque prender un anuncio en una campania viva lo decide Bruno.

EL TEXTO SIGUE EL FORMATO DE `04-reel1-el-libro` -- promesa, recorrido,
salvedad, formato -- que es el que Bruno aprobo para biologia el 28/11. Sin
emojis: regla del 21/11/2026. Los de maths que estan en el aire son del 18/11 y
los llevan; los nuevos no.

EL ENLACE VA CON `www`. `08` apunta a physicsstudylab.com/maths, que devuelve
un 308 a www: un salto de mas en el movil. El 308 conserva la query, asi que el
UTM no se pierde, pero el salto si se puede evitar. Es lo unico que no se copia
del anuncio que gana, y no es una variable creativa.

NO CREA NADA SI LA PUERTA DEL REEL ESTA EN ROJO. Antes de tocar Meta corre
scripts/maths5_gate.py: un anuncio es irreversible una vez que entrega, y el
render puede haber cambiado desde la ultima vez que se miro.

Uso:
    python3 subir-maths-5.py            # ensayo: dice que haria
    python3 subir-maths-5.py --aplicar  # lo sube, pausado
"""
import argparse
import importlib.util
import json
import pathlib
import subprocess
import sys

RAIZ = pathlib.Path(__file__).parent
VIDEOS = pathlib.Path.home() / "Documents" / "physicstudylab-videos"

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta, ACT = mod.meta, mod.ACT
subir_video, miniatura, automatizaciones = (mod.subir_video, mod.miniatura,
                                            mod.automatizaciones)

CAMPANIA = "120248252407750519"
CONJUNTO = "120248252989660519"
PAGINA = "1286877647842413"
IG = "17841437509345305"
CLAVE = "10-reel5-cinco-partes"
VIDEO = VIDEOS / "out" / "maths-5.mp4"
ENLACE = "https://www.physicsstudylab.com/maths"
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=maths_uk_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

TITULO = "Maths, drawn before it is explained"
PROMESA = ("Maths, drawn before it is explained. One concept, one page, "
           "one picture.")
RECORRIDO = (
    "Two brackets multiplied, as the area of a rectangle — four pieces, four "
    "terms, and expanding stops being a rule to remember. Everything a parabola "
    "gets asked for, on one curve. One scale factor, and how lengths, areas and "
    "volumes each follow it. Why sine theta equals a half has no single answer, "
    "read straight off the wave. And the line that fits ten points, with the "
    "number that says how well.")
SALVEDAD = (
    "Mapped concept by concept to GCSE Higher, Cambridge IGCSE 0580 Extended "
    "and South Africa's NSC, with the map at the front. Several topics in it "
    "sit above GCSE Foundation, so if you are resitting Foundation this is not "
    "the book for you yet.")
FORMATO = "95 pages, A4, made to be printed and written on. £20.40."
PIE = "36 concepts · 95 pages · 30-day guarantee"

# Si alguna aparece en el texto, no se crea NADA.
#   «link in bio»  -> es pago y lleva boton: el clic cae en la landing
#   «£17»          -> el neto; lo que cobra la tarjeta es £20,40
#   «foundation is covered» -> la propia landing dice que NO
#   el resto       -> promesas que la pagina no hace, o reseñas que no existen
PROHIBIDO = ["link in bio", "£17", "£13.99", "limited time", "instant download",
             "most people get", "reviews", "students say", "guaranteed",
             "pass your exam", "foundation is covered"]


def texto():
    return "\n\n".join([PROMESA, RECORRIDO, SALVEDAD, FORMATO])


def puerta():
    r = subprocess.run([sys.executable, "-I", "scripts/maths5_gate.py"],
                       cwd=VIDEOS, capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def con_identidad(campos, historia):
    """`instagram_user_id` va A NIVEL DE CREATIVO, no dentro de object_story_spec.

    Si la cuenta publicitaria no tiene acceso a @studylab.ok, Meta rebota: el
    anuncio se crea igual derivando la identidad de la pagina. Eso se arregla
    por interfaz, nunca por API.
    """
    ok, cre = meta("POST", f"{ACT}/adcreatives",
                   {**campos, "instagram_user_id": IG,
                    "object_story_spec": json.dumps(historia)})
    if ok:
        return True, cre, "studylab.ok"
    ok, cre = meta("POST", f"{ACT}/adcreatives",
                   {**campos, "object_story_spec": json.dumps(historia)})
    return ok, cre, "SIN IDENTIDAD DE INSTAGRAM"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()

    todo = (texto() + TITULO + PIE).lower()
    malas = [x for x in PROHIBIDO if x in todo]
    if malas:
        sys.exit("  NO lo subo: el texto dice " + ", ".join(f"«{m}»" for m in malas))

    if not VIDEO.exists():
        sys.exit(f"  NO lo subo: falta el render {VIDEO}")

    verde, salida = puerta()
    print("puerta del reel:", "verde" if verde else "ROJA")
    if not verde:
        sys.exit("  NO lo subo:\n" + salida)

    ok, s = meta("GET", f"{CAMPANIA}/adsets", {"fields": "id,name,status", "limit": 10})
    conj = next((x for x in s.get("data", []) if x["id"] == CONJUNTO), None)
    if conj is None:
        sys.exit(f"  NO lo subo: el conjunto {CONJUNTO} no esta en esta campania")
    print(f"conjunto destino: {conj['name']}  ({conj['status']})")

    ok, d = meta("GET", f"{CAMPANIA}/ads", {"fields": "name,status", "limit": 60})
    if any(x["name"] == CLAVE for x in d.get("data", [])):
        sys.exit(f"  NO lo subo: ya existe un anuncio llamado {CLAVE}")
    print(f"anuncios que ya estan: {len(d.get('data', []))}, ninguno se toca")

    print(f"\nanuncio   {CLAVE}   (quedara PAUSED)")
    print(f"video     {VIDEO.name}  ({VIDEO.stat().st_size // 1024} KB)")
    print(f"titulo    {TITULO}")
    print(f"enlace    {ENLACE}")
    print(f"pie       {PIE}\n")
    for p in texto().split("\n\n"):
        print("  " + p)

    if not a.aplicar:
        print("\nENSAYO. No se subio nada.")
        print("Para hacerlo: python3 subir-maths-5.py --aplicar")
        return

    print("\nsubiendo el video...")
    ok, vid = subir_video(VIDEO)
    if not ok:
        sys.exit(f"  no pude subir el video: {vid}")
    print(f"  video {vid}")

    # SIN MINIATURA EL CREATIVO SE RECHAZA. Meta tarda en generarla, asi que
    # `miniatura()` reintenta; si no llega, se corta ANTES de crear nada mas.
    print("  esperando la miniatura...")
    thumb = miniatura(vid)
    if not thumb:
        sys.exit("  no pude subirlo: Meta no genero la miniatura del video")

    historia = {"page_id": PAGINA, "video_data": {
        "video_id": vid, "image_url": thumb, "title": TITULO,
        "message": texto(), "link_description": PIE,
        "call_to_action": {"type": "LEARN_MORE", "value": {"link": ENLACE}}}}
    campos = {"name": f"{CLAVE} | creativo", "url_tags": TAGS}
    # Las automatizaciones se copian del anuncio que vende, para que Meta no le
    # aplique a este unas por defecto distintas y la comparacion se ensucie.
    dof = automatizaciones()
    if dof:
        campos["degrees_of_freedom_spec"] = json.dumps(dof)
    ok, cre, quien = con_identidad(campos, historia)
    if not ok:
        sys.exit(f"  no pude crear el creativo: {cre}")
    print(f"  creativo {cre['id']}   identidad: {quien}")

    ok, ad = meta("POST", f"{ACT}/ads", {
        "name": CLAVE, "adset_id": CONJUNTO,
        "creative": json.dumps({"creative_id": cre["id"]}), "status": "PAUSED"})
    if not ok:
        sys.exit(f"  no pude crear el anuncio: {ad}")
    print(f"  anuncio {ad['id']}")

    ok, d = meta("GET", f"{CAMPANIA}/ads",
                 {"fields": "name,status,effective_status", "limit": 60})
    print("\nestado del conjunto despues:")
    for x in sorted(d["data"], key=lambda y: y["name"]):
        if x["status"] == "ACTIVE" or x["name"] == CLAVE:
            print(f'  {x["name"]:28s} {x["status"]:8s}/{x["effective_status"]}')


if __name__ == "__main__":
    main()
