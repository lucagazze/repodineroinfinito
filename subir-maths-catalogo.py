#!/usr/bin/env python3
"""Sube `maths-catalogo` PAUSADO al conjunto que ya corre. No prende nada.

QUE ES. No es un cuarto brazo del test de formato. `08`, `10` y `11` se
comparan entre si porque comparten todo menos el cuerpo; este cambia el
cuerpo, el ritmo y el argumento a la vez. Es otra apuesta -- vender el TAMANIO
del aparato en vez de un concepto -- y su resultado no se lee contra los otros.

POR QUE ENTRA PAUSADO Y SE QUEDA PAUSADO. La campania reparte 35 USD/dia entre
tres anuncios que todavia no terminaron de juntar datos. Un cuarto los deja a
todos sin muestra. Entra cargado para estar listo cuando la lectura mate a uno
de los tres; hasta entonces no gasta nada.

EL MATERIAL QUE MUESTRA NO SALIO NUNCA EN CAMARA: las siete portadas de parte,
el mapa del syllabus, el glosario de command words, las dos hojas de formulas
enfrentadas, las respuestas de los 36 quick checks y el indice.

EL TEXTO NO PROMETE MAS DE LO QUE SE VE. Solo nombra como incluidos los dos
bonos que la base marca `role='bonus'` a £0,00: The Formula Sheet y Command
Words. Maths Solved, Marked, las 40 Cards y The Last Week se cobran, asi que no
se nombran como incluidos ni aqui ni en el video.

NO CREA NADA SI LA PUERTA DEL REEL ESTA EN ROJO.

Uso:
    python3 subir-maths-catalogo.py            # ensayo
    python3 subir-maths-catalogo.py --aplicar  # lo sube, PAUSADO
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
CLAVE = "12-catalogo-completo"
VIDEO = VIDEOS / "out" / "maths-catalogo.mp4"
PUERTA = "scripts/maths_catalogo_gate.py"
ENLACE = "https://www.physicsstudylab.com/maths"
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=maths_uk_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

TITULO = "Seven parts. Thirty-six concepts. All of it drawn"
PROMESA = (
    "Seven parts, thirty-six concepts, and a page at the front that says which "
    "of them your paper actually asks for: NSC, GCSE Higher and Cambridge "
    "IGCSE 0580 Extended, mapped concept by concept.")
RECORRIDO = (
    "Every concept gets its own spread, the idea on the left and the drawing "
    "with a worked check on the right. At the back: a command-words glossary, "
    "the NSC and GCSE formula lists side by side so you can see which one your "
    "board hands you, worked answers to all thirty-six checks, and an index.")
# Los unicos dos que `funnel_items` marca role='bonus' a £0,00.
SALVEDAD = (
    "The Formula Sheet and Command Words come with it at no extra cost. "
    "Several topics sit above GCSE Foundation, so if you are resitting "
    "Foundation this is not the book for you yet.")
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
        print("Para hacerlo: python3 subir-maths-catalogo.py --aplicar")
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
