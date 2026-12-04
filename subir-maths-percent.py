#!/usr/bin/env python3
"""Sube `maths-percent-ad` PAUSADO al conjunto que ya corre. No prende nada.

QUE ES. El tercer brazo de la campania UK de maths. Los dos que estan son
recorridos de paginas (`PageTourReel`): `08-reel1-libro-ad`, con hojas viejas,
y `10-reel5-cinco-partes`, con hojas nuevas. Este trae el formato distinto --
un concepto animado -- con el MISMO cierre que los otros dos.

LA PREGUNTA QUE SEPARA. Al 02/12/2026 el video de reel 1 lleva 23.886
impresiones entre sus dos subidas, su CTR cayo de 5,71% a 2,9% y el CPM subio
de 23 a 38. No sabiamos si lo gastado eran ESAS HOJAS o era HOJEAR EL LIBRO.
Con los tres brazos juntos la respuesta se lee sola:
    reel1    hojas viejas, formato viejo
    reel5    hojas nuevas, formato viejo
    este     formato nuevo

LO QUE SE MANTUVO CONSTANTE, Y LO QUE NO. Igual a los otros dos: el conjunto,
el boton, el enlace, los UTM, la pagina, la identidad de Instagram, el pie, y
el CIERRE del video -- que no es parecido, es el mismo componente `Outro` de
`PageTourReel`, comprobado byte por byte contra `MCTA_AD` por la puerta.
Distinto: el cuerpo del video y, con el, el parrafo de apertura del texto. Un
texto que contradiga lo que el video muestra seria peor que uno que no se
puede comparar; los dos ultimos parrafos -- la salvedad y el formato -- son
los mismos de `10-reel5-cinco-partes`, palabra por palabra.

SIN EMOJIS NI HASHTAGS, aunque `08` los lleve: `08` es del 18/11 y la regla es
del 21/11/2026. Los nuevos no los llevan, igual que `10`.

LOS CONCEPTOS DEL RECORRIDO NO SON INVENTADOS: son los cinco que ya lista el
texto vivo de `08-reel1-libro-ad`, verificados contra la landing.

NO CREA NADA SI LA PUERTA DEL REEL ESTA EN ROJO. Un anuncio es irreversible
una vez que entrega, y el render puede haber cambiado desde que se miro.

Uso:
    python3 subir-maths-percent.py            # ensayo: dice que haria
    python3 subir-maths-percent.py --aplicar  # lo sube, PAUSADO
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
CLAVE = "11-concepto-porcentaje"
VIDEO = VIDEOS / "out" / "maths-percent-ad.mp4"
PUERTA = "scripts/mathspct_ad_gate.py"
ENLACE = "https://www.physicsstudylab.com/maths"
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=maths_uk_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

TITULO = "Percentage change, and how to go back"
PROMESA = (
    "Twenty per cent off sixty pounds is forty-eight. Going back is not adding "
    "twenty per cent: it is dividing by the same zero point eight. One of "
    "thirty-six concepts, each one drawn before it is explained.")
RECORRIDO = (
    "Also inside: where sine and cosine come from, one circle and both of them. "
    "What a derivative really is, drawn rather than defined. Six circle "
    "theorems, each with its reason. And upper and lower bounds, for what a "
    "rounded number really stands for.")
# Identicos a los de `10-reel5-cinco-partes`.
SALVEDAD = (
    "Mapped concept by concept to GCSE Higher, Cambridge IGCSE 0580 Extended "
    "and South Africa's NSC, with the map at the front. Several topics in it "
    "sit above GCSE Foundation, so if you are resitting Foundation this is not "
    "the book for you yet.")
FORMATO = "95 pages, A4, made to be printed and written on. £20.40."
PIE = "36 concepts · 95 pages · 30-day guarantee"

PROHIBIDO = ["link in bio", "£17", "£13.99", "limited time", "instant download",
             "most people get", "everyone gets", "reviews", "students say",
             "guaranteed", "pass your exam", "foundation is covered"]


def texto():
    return "\n\n".join([PROMESA, RECORRIDO, SALVEDAD, FORMATO])


def puerta():
    r = subprocess.run([sys.executable, PUERTA], cwd=VIDEOS,
                       capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def con_identidad(campos, historia):
    """`instagram_user_id` va A NIVEL DE CREATIVO. Si la cuenta no tiene acceso
    a @studylab.ok, Meta rebota y el anuncio sale con la identidad de la
    pagina; eso se arregla por interfaz, nunca por API."""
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
    activos = [x["name"] for x in d.get("data", []) if x["status"] == "ACTIVE"]
    print(f"anuncios que ya estan: {len(d.get('data', []))} "
          f"({len(activos)} activos), ninguno se toca")

    print(f"\nanuncio   {CLAVE}   (quedara PAUSED)")
    print(f"video     {VIDEO.name}  ({VIDEO.stat().st_size // 1024} KB)")
    print(f"titulo    {TITULO}")
    print(f"enlace    {ENLACE}")
    print(f"pie       {PIE}\n")
    for p in texto().split("\n\n"):
        print("  " + p + "\n")

    if not a.aplicar:
        print("ENSAYO. No se subio nada.")
        print("Para hacerlo: python3 subir-maths-percent.py --aplicar")
        return

    print("subiendo el video...")
    ok, vid = subir_video(VIDEO)
    if not ok:
        sys.exit(f"  no pude subir el video: {vid}")
    print(f"  video {vid}")

    print("  esperando la miniatura...")
    thumb = miniatura(vid)
    if not thumb:
        sys.exit("  no pude subirlo: Meta no genero la miniatura del video")

    historia = {"page_id": PAGINA, "video_data": {
        "video_id": vid, "image_url": thumb, "title": TITULO,
        "message": texto(), "link_description": PIE,
        "call_to_action": {"type": "LEARN_MORE", "value": {"link": ENLACE}}}}
    campos = {"name": f"{CLAVE} | creativo", "url_tags": TAGS}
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
