#!/usr/bin/env python3
"""Sube `bio-catalogo` PAUSADO al conjunto que ya corre. No prende nada.

QUE ES. El mismo formato que `maths-catalogo` -- barrer TODO el material en
vez de mostrar cinco hojas -- sobre el libro de biologia, que tiene mejor
material para el: 12 portadas de parte contra 7, un mapa del syllabus de tres
hojas y los DIEZ PRACTICOS OBLIGATORIOS con una hoja cada uno, que es lo
concreto que un alumno de AQA 8461 teme. Ninguna de esas hojas sale en los
tres anuncios vivos.

POR QUE ENTRA PAUSADO Y SE QUEDA PAUSADO. La campania de biologia tiene 30
USD/dia, dos dias de vida y 37,65 USD gastados en total. Un solo anuncio
vende (`bio-3-herencia`: 23,62 USD, 2 pedidos, CTR 4,65%) y nada esta quemado
todavia. Un cuarto creativo ahora reparte una muestra que ya es chica. Entra
cargado para cuando `bio-3` se canse -- que es lo que en maths no tuvimos a
tiempo.

Y UNA ADVERTENCIA HONESTA: el de maths no tiene un solo dato, esta pausado y
nunca entrego. Esto no es aplicar algo probado, es duplicar una apuesta. La
razon para hacerla igual es que el material de biologia encaja bien, no que
el formato este validado.

EL TEXTO NO PROMETE MAS DE LO QUE SE VE. Solo nombra como incluidos los dos
bonos que la base marca `role='bonus'` a £0,00: The Words of Biology y
Biology Revision Cards. Solved, Marked, Hard Topics, Beyond the Syllabus y
The Final Book se cobran, asi que no se nombran como incluidos ni aqui ni en
el video.

NO CREA NADA SI LA PUERTA DEL REEL ESTA EN ROJO.

Uso:
    python3 subir-bio-catalogo.py            # ensayo
    python3 subir-bio-catalogo.py --aplicar  # lo sube, PAUSADO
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

CAMPANIA = "120248627868280519"
CONJUNTO = "120248628067540519"
PAGINA = "1286877647842413"
IG = "17841437509345305"
CLAVE = "bio-4-catalogo"
VIDEO = VIDEOS / "out" / "bio-catalogo.mp4"
PUERTA = "scripts/bio_catalogo_gate.py"
ENLACE = "https://www.physicsstudylab.com/biology"
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=biology_uk_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

TITULO = "Twelve parts, and the ten practicals"
PROMESA = (
    "Biology, drawn instead of described. Twelve parts, a hundred and "
    "thirty-six pages, and three pages at the back that map every section of "
    "AQA 8461 to the page it is on.")
RECORRIDO = (
    "The ten required practicals get a page each: what you vary, what you "
    "record, what must be shown, the method step by step, and what the exam "
    "has actually asked about it. At the back: the six command words that "
    "carry the marks, everything the specification assesses in one list, and "
    "how big each topic really is, counted rather than guessed.")
# The Words of Biology y Biology Revision Cards son las dos unicas filas con
# role='bonus' y £0,00. El resto de la escalera se cobra.
SALVEDAD = (
    "The Words of Biology and the revision cards come with it at no extra "
    "cost. It is written to AQA GCSE Biology 8461: useful if you are sitting "
    "it, ignorable if you are just here for the biology.")
FORMATO = "136 pages, A4, made to be printed and written on. £20.40."
PIE = "136 illustrated pages, A4, delivered by email."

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
        print("Para hacerlo: python3 subir-bio-catalogo.py --aplicar")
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
