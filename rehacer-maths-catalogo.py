#!/usr/bin/env python3
"""Reemplaza el video de `12-catalogo-completo` por el render corregido.

QUE SE ARREGLO. En la rafaga de apertura el fundido entre hoja y hoja ocupaba
dos de los once cuadros del paso, asi que una hoja de cada once se dibujaba al
45% de opacidad. En movimiento casi no se nota; en un fotograma congelado la
hoja aparece lavada sobre el fondo navy. El render nuevo corta en un cuadro.

POR QUE SE PUEDE HACER SIN COSTO. El anuncio esta PAUSADO y nunca entrego: no
hay aprendizaje que reiniciar ni gasto que perder. Si ya estuviera corriendo,
reapuntar el creativo le borraria la fase de aprendizaje y habria que pensarlo
dos veces.

UN CREATIVO NO SE EDITA: en Meta es inmutable. Hay que subir el video nuevo,
crear otro creativo con el MISMO texto -- que se lee de `subir-maths-catalogo.py`,
para que no haya dos copias que puedan separarse -- y reapuntar el anuncio. El
anuncio conserva su id, su nombre y su `utm_content`, asi que lo que se mida
despues sigue siendo del mismo anuncio.

QUEDA PAUSADO. El estado vive en el anuncio, no en el creativo; igual se
comprueba al final y se avisa si cambio.

ES REVERSIBLE: el creativo viejo esta escrito aca abajo.

Uso:
    python3 rehacer-maths-catalogo.py            # ensayo
    python3 rehacer-maths-catalogo.py --aplicar  # lo cambia
    python3 rehacer-maths-catalogo.py --revertir --aplicar
"""
import argparse, importlib.util, json, pathlib, subprocess, sys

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

ANUNCIO = "120248691692690519"
CREATIVO_VIEJO = "2330376227536368"     # el del render con el fundido largo
CREATIVO_NUEVO = "1189298210213541"     # el que dejo esta corrida, 02/12
PAGINA = "1286877647842413"
IG = "17841437509345305"

_s = importlib.util.spec_from_file_location("s", RAIZ / "subir-maths-catalogo.py")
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

    ok, ad = meta("GET", ANUNCIO, {"fields": "name,status,effective_status,creative{id}"})
    if not ok:
        sys.exit(f"  no pude leer el anuncio: {ad}")
    print(f'antes   {ad["name"]}  {ad["status"]}/{ad["effective_status"]}  '
          f'creativo {ad["creative"]["id"]}')

    if a.revertir:
        # EL REVERT CADUCA, y por eso se comprueba. Despues de que este script
        # reapunto el creativo, Bruno le asigno la identidad de Instagram por
        # interfaz, y esa asignacion crea OTRO creativo encima. Volver a
        # `CREATIVO_VIEJO` ahora no desharia «mi cambio»: desharia tambien el
        # suyo, y devolveria el anuncio al render con el fundido largo Y sin
        # identidad. Si el estado se movio, este script ya no sabe a donde
        # volver y lo dice en vez de adivinar.
        actual = ad["creative"]["id"]
        if actual != CREATIVO_NUEVO:
            sys.exit(f"  NO revierto: el creativo de ahora es {actual}, no el que\n"
                     f"  dejo este script ({CREATIVO_NUEVO}). Alguien lo cambio\n"
                     "  despues -- muy probablemente al asignarle la identidad de\n"
                     "  Instagram por interfaz, que crea un creativo nuevo.\n"
                     f"  Volver a {CREATIVO_VIEJO} traeria de vuelta el render viejo.\n"
                     "  Decidilo mirando el estado, no con este atajo.")
        if not a.aplicar:
            return print(f"\nENSAYO. Volveria al creativo {CREATIVO_VIEJO}.")
        ok, r = meta("POST", ANUNCIO,
                     {"creative": json.dumps({"creative_id": CREATIVO_VIEJO})})
        return print("vuelto atras" if ok else f"ERROR: {r}")

    # El guardia mide ENTREGA, no estado. La primera version exigia PAUSED y
    # freno de mas: el anuncio se habia encendido al asignarle la identidad de
    # Instagram por interfaz, pero seguia con cero impresiones. Lo que hay que
    # proteger es el aprendizaje, y un anuncio que nunca entrego no tiene
    # ninguno que perder -- este pausado o prendido.
    ok, ins = meta("GET", f"{ANUNCIO}/insights",
                   {"date_preset": "maximum", "fields": "spend,impressions"})
    datos = (ins.get("data") or [{}])[0] if ok else {}
    impr = int(datos.get("impressions") or 0)
    gasto = float(datos.get("spend") or 0)
    print(f"entrega de por vida: {impr} impresiones, {gasto:.2f} USD")
    if impr > 0:
        sys.exit(f"  NO lo toco: ya entrego {impr} impresiones. Reapuntar el "
                 "creativo le reinicia la fase de aprendizaje, y eso se decide "
                 "mirando lo que lleva medido, no de paso.")

    r = subprocess.run([sys.executable, _m.PUERTA], cwd=VIDEOS,
                       capture_output=True, text=True)
    print("puerta del reel:", "verde" if r.returncode == 0 else "ROJA")
    if r.returncode != 0:
        sys.exit("  NO lo toco:\n" + (r.stdout + r.stderr).strip())

    if not _m.VIDEO.exists():
        sys.exit(f"  falta el render {_m.VIDEO}")
    print(f"video   {_m.VIDEO.name}  ({_m.VIDEO.stat().st_size // 1024} KB)")

    if not a.aplicar:
        print("\nENSAYO. Subiria el video nuevo, crearia un creativo igual con el "
              "mismo texto\ny apuntaria el anuncio a el. Seguiria PAUSED.")
        return print("Para hacerlo: python3 rehacer-maths-catalogo.py --aplicar")

    print("\nsubiendo el video...")
    ok, vid = subir_video(_m.VIDEO)
    if not ok:
        sys.exit(f"  no pude subir el video: {vid}")
    print(f"  video {vid}")
    thumb = miniatura(vid)
    if not thumb:
        sys.exit("  no sigo: Meta no devolvio la miniatura")

    historia = {"page_id": PAGINA, "video_data": {
        "video_id": vid, "image_url": thumb, "title": _m.TITULO,
        "message": _m.texto(), "link_description": _m.PIE,
        "call_to_action": {"type": "LEARN_MORE", "value": {"link": _m.ENLACE}}}}
    campos = {"name": f"{_m.CLAVE} | creativo v2", "url_tags": _m.TAGS,
              "object_story_spec": json.dumps(historia)}
    dof = automatizaciones()
    if dof:
        campos["degrees_of_freedom_spec"] = json.dumps(dof)

    ok, cre = meta("POST", f"{ACT}/adcreatives", {**campos, "instagram_user_id": IG})
    quien = "studylab.ok"
    if not ok:
        ok, cre = meta("POST", f"{ACT}/adcreatives", campos)
        quien = "SIN IDENTIDAD DE INSTAGRAM"
    if not ok:
        sys.exit(f"  no pude crear el creativo: {cre}\n  el anuncio sigue intacto")
    print(f"  creativo nuevo {cre['id']}   identidad: {quien}")

    ok, r2 = meta("POST", ANUNCIO, {"creative": json.dumps({"creative_id": cre["id"]})})
    if not ok:
        sys.exit(f"  no pude reapuntarlo: {r2}\n"
                 f"  sigue con {CREATIVO_VIEJO}, no se rompio nada")

    ok, ad = meta("GET", ANUNCIO, {"fields": "name,status,effective_status,creative{id}"})
    print(f'\ndespues {ad["name"]}  {ad["status"]}/{ad["effective_status"]}  '
          f'creativo {ad["creative"]["id"]}')
    if ad["status"] != "PAUSED":
        print("  OJO: el anuncio YA NO esta pausado. Revisalo.")
    print("\npara volver atras: python3 rehacer-maths-catalogo.py --revertir --aplicar")


if __name__ == "__main__":
    main()
