#!/usr/bin/env python3
"""Le pone la identidad de @studylab.ok al creativo de `10-reel5-cinco-partes`.

POR QUE HACE FALTA. El anuncio se creo el 30/11 cuando la cuenta publicitaria
todavia no tenia acceso a la cuenta de Instagram, asi que el creativo quedo sin
`instagram_user_id` y Meta le deriva la identidad de la pagina. `08-reel1-libro-ad`,
contra el que se compara, SI la lleva. Dos anuncios que salen con cabecera
distinta no son el mismo test.

UN CREATIVO NO SE EDITA. En Meta es inmutable: no hay PATCH que le agregue la
identidad. Hay que crear otro igual con `instagram_user_id` y reapuntar el
anuncio. El anuncio sigue siendo el mismo (mismo id, mismo nombre, mismo
`utm_content`), asi que lo que ya se midio no se pierde de la base.

LO QUE SI CUESTA: reapuntar el creativo reinicia la fase de aprendizaje del
anuncio. Por eso se hace AHORA, recien prendido y con poco gasto encima, y no
mas adelante.

ES REVERSIBLE: el id del creativo viejo se imprime y queda escrito aca abajo.

Uso:
    python3 identidad-maths-5.py            # ensayo
    python3 identidad-maths-5.py --aplicar  # lo cambia
"""
import argparse
import importlib.util
import json
import pathlib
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
miniatura, automatizaciones = mod.miniatura, mod.automatizaciones

ANUNCIO = "120248658425850519"
CREATIVO_VIEJO = "1136807988980687"      # sin identidad; a esto se vuelve
VIDEO = "1097960023263990"
PAGINA = "1286877647842413"
IG = "17841437509345305"

# El texto se lee del script que lo subio, para que no haya dos copias que
# puedan separarse.
_s = importlib.util.spec_from_file_location("s", RAIZ / "subir-maths-5.py")
_m = importlib.util.module_from_spec(_s)
_b = sys.argv[:]; sys.argv = ["x"]
try: _s.loader.exec_module(_m)
except SystemExit: pass
sys.argv = _b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--revertir", action="store_true")
    a = ap.parse_args()

    ok, ad = meta("GET", ANUNCIO,
                  {"fields": "name,status,effective_status,creative{id,instagram_user_id}"})
    if not ok:
        sys.exit(f"  no pude leer el anuncio: {ad}")
    cr = ad.get("creative", {})
    print(f'anuncio  {ad["name"]}  {ad["status"]}/{ad["effective_status"]}')
    print(f'creativo {cr.get("id")}  identidad actual: {cr.get("instagram_user_id") or "NINGUNA"}')

    if a.revertir:
        if not a.aplicar:
            print(f"\nENSAYO. Volveria al creativo {CREATIVO_VIEJO}.")
            return
        ok, r = meta("POST", ANUNCIO,
                     {"creative": json.dumps({"creative_id": CREATIVO_VIEJO})})
        return print("vuelto atras" if ok else f"ERROR: {r}")

    if cr.get("instagram_user_id") == IG:
        return print("\nYa tiene la identidad. No hay nada que hacer.")

    if not a.aplicar:
        print(f"\nENSAYO. Crearia un creativo igual con instagram_user_id={IG}")
        print(f"y apuntaria el anuncio {ANUNCIO} a el. Nada tocado.")
        print("Para hacerlo: python3 identidad-maths-5.py --aplicar")
        return

    thumb = miniatura(VIDEO)
    if not thumb:
        sys.exit("  no sigo: Meta no devolvio la miniatura del video")

    historia = {"page_id": PAGINA, "video_data": {
        "video_id": VIDEO, "image_url": thumb, "title": _m.TITULO,
        "message": _m.texto(), "link_description": _m.PIE,
        "call_to_action": {"type": "LEARN_MORE", "value": {"link": _m.ENLACE}}}}
    campos = {"name": f"{_m.CLAVE} | creativo con identidad", "url_tags": _m.TAGS,
              "instagram_user_id": IG,
              "object_story_spec": json.dumps(historia)}
    dof = automatizaciones()
    if dof:
        campos["degrees_of_freedom_spec"] = json.dumps(dof)

    ok, nuevo = meta("POST", f"{ACT}/adcreatives", campos)
    if not ok:
        sys.exit(f"\n  NO lo cambie. Meta rechazo la identidad:\n  {nuevo}\n"
                 "  La asignacion de la cuenta de Instagram todavia no esta hecha.")
    print(f"\ncreativo nuevo {nuevo['id']}  (con identidad)")

    ok, r = meta("POST", ANUNCIO,
                 {"creative": json.dumps({"creative_id": nuevo["id"]})})
    if not ok:
        sys.exit(f"  no pude reapuntar el anuncio: {r}\n"
                 f"  el anuncio sigue con {CREATIVO_VIEJO}, no se rompio nada")

    ok, ad = meta("GET", ANUNCIO,
                  {"fields": "name,status,effective_status,creative{id,instagram_user_id}"})
    cr = ad.get("creative", {})
    print(f'\ndespues   {ad["name"]}  {ad["status"]}/{ad["effective_status"]}')
    print(f'          creativo {cr.get("id")}  identidad: {cr.get("instagram_user_id") or "NINGUNA"}')
    print(f'\npara volver atras: python3 identidad-maths-5.py --revertir --aplicar')


if __name__ == "__main__":
    main()
