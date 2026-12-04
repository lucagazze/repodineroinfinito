#!/usr/bin/env python3
"""El suplente britanico: el mismo texto que vende, con el OTRO video. PAUSADO.

POR QUE HACE FALTA, MEDIDO EL 12/11/2026. La campania «UK | CBO | Maths
Illustrated» cuelga de un solo anuncio:

    anuncio                   gasto   checkouts   pedidos
    04-reel1-el-libro        197,76       57        15
    02-a1-honestidad          37,11        0         0
    01-reel3-formula-sheet    17,97        0         0
    03-a2-porcentaje           3,59        0         0

Los otros tres estan pausados y entre los tres quemaron 58,67 USD sin un solo
checkout. Cuando el ganador se gaste, el CPA salta sin aviso -- es exactamente
lo que le paso a Fisica con `05 Sales-Book`: 98 ventas a 11,75 y despues el CPA
fue 10 -> 41 -> 87 en seis dias. Se gasta el creativo, no el mercado.

QUE CAMBIA, Y SOLO ESO: EL VIDEO.

El cuerpo, el titulo, el `link_description`, el boton, el destino y las
etiquetas UTM NO SE ESCRIBEN A MANO: se LEEN del anuncio que vende
(120248252991190519) y se copian tal cual. Por dos razones:

  1. no hay forma de equivocarse transcribiendo, y
  2. deja el experimento limpio. Si el texto tambien cambiara, un resultado
     distinto no diria si fue el video o la redaccion.

LA HIPOTESIS QUE ESTO PRUEBA, por fin con su control. `MATHS4` se construyo
para ver si ABRIR EN UNA PAGINA le gana a ABRIR EN LA TAPA. Nunca se probo:
`maths-4` no corrio en el Reino Unido y `maths-1` no corrio en Sudafrica, asi
que la unica comparacion existente mezclaba creativo con pais (CPM de 2,52
contra 20,30, subastas que no se parecen). Con este anuncio los dos videos
corren en el MISMO conjunto, mismo publico, mismo presupuesto y MISMO TEXTO.

    04-reel1-el-libro      abre en la TAPA     (video 1859460591912405)
    05-reel4-pagina        abre en la PAGINA 53 (out/maths-4.mp4)

NO CUESTA NI UN RENDER: `out/maths-4.mp4` ya existe desde el 8/11 y ya cierra
con el renglon britanico, «£13.99 · 95 pages · 30-day guarantee» -- se miro el
ultimo fotograma. Las cinco paginas que recorre (53, 39, 63, 79, 85) salen del
PDF que se entrega, a 150 dpi.

LAS ETIQUETAS UTM SON LO QUE HACE QUE SE PUEDA MEDIR. El `utm_content` de los
anuncios britanicos es `{{ad.name}}`, y por eso las 15 ventas se pueden atribuir
al anuncio exacto. Por eso el nombre va sin emoji ni espacios raros: viaja
dentro de una URL.

LO QUE ESTE ANUNCIO HEREDA Y NO ARREGLA: el cuerpo dice «£13.99», que es lo que
muestra la landing, pero el comprador britanico paga £16,79 (13,99 x 1,20 de
IVA) -- los pedidos #32, #28, #25, #16, #15, #13, #11 pagaron todos 16,79.
Cambiarlo SOLO en este anuncio pondria dos precios distintos en el mismo
conjunto y arruinaria la comparacion. Es una decision de landing y checkout,
aparte de esta prueba.

QUEDA PAUSADO. El interruptor lo da Bruno.

Uso:
    python3 anuncio-uk-pagina.py            # ensayo
    python3 anuncio-uk-pagina.py --crear    # lo crea PAUSADO
"""
import argparse, importlib.util, json, pathlib, sys

RAIZ = pathlib.Path(__file__).parent
VIDEO = RAIZ.parent / "physicstudylab-videos/out/maths-4.mp4"
CONJUNTO = "120248252989660519"       # «Maths | Broad UK», el que corre
MODELO = "120248252991190519"         # «04-reel1-el-libro», el que vende
NOMBRE = "05-reel4-pagina-primero"    # viaja en la URL: sin emoji ni espacios

# Lo que el texto heredado NO puede decir. Si aparece alguna, no se crea.
PROHIBIDO = ["Link in bio", "Mathematical Literacy", "R299", "instant download",
             "limited time", "page 64"]
# Lo que SI tiene que decir, o el anuncio modelo cambio y hay que mirarlo.
ESPERADO = ["36 concepts", "95 pages", "£13.99", "GCSE Higher"]

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta, ACT, PAGINA, IG = mod.meta, mod.ACT, mod.PAGINA, mod.IG


def main(ensayo):
    if not VIDEO.exists():
        sys.exit(f"  NO lo creo: falta el render {VIDEO}")

    ok, m = meta("GET", MODELO, {"fields": "name,creative{url_tags,object_story_spec}"})
    if not ok:
        sys.exit(f"  no pude leer el anuncio modelo: {m}")
    cr = m["creative"]
    vd = cr["object_story_spec"]["video_data"]
    tags = cr.get("url_tags")
    texto = vd["message"]

    malas = [x for x in PROHIBIDO if x.lower() in texto.lower()]
    faltan = [x for x in ESPERADO if x not in texto]
    if malas:
        sys.exit(f"  NO lo creo: el texto del modelo dice {malas}")
    if faltan:
        sys.exit(f"  NO lo creo: al texto del modelo le faltan {faltan} "
                 f"-- cambio el anuncio que vende, hay que mirarlo")
    if not tags or "{{ad.name}}" not in tags:
        sys.exit(f"  NO lo creo: el modelo no trae utm_content={{{{ad.name}}}} "
                 f"({tags!r}); sin eso la venta no se puede atribuir")
    if vd["video_id"] == "":
        sys.exit("  NO lo creo: el modelo no tiene video")

    print(f"\n### {NOMBRE}   ·   conjunto {CONJUNTO}")
    print(f"    copiado de    {m['name']} ({MODELO})")
    print(f"    video NUEVO   {VIDEO.name} ({VIDEO.stat().st_size/1e6:.2f} MB), "
          f"abre en la pagina 53")
    print(f"    video del que {vd['video_id']}, abre en la tapa")
    print(f"    titulo        {vd['title']!r}")
    print(f"    pie           {vd.get('link_description')!r}")
    print(f"    destino       {vd['call_to_action']['value']['link']}")
    print(f"    utm           {tags}")
    print(f"    cuerpo        {len(texto)} caracteres, identico al del modelo")
    print(f"                  dice {ESPERADO} · ninguna de las {len(PROHIBIDO)} prohibidas")
    if ensayo:
        return print("\n    [ensayo: no se escribio nada]\n")

    ok, vid = mod.subir_video(VIDEO)
    if not ok:
        return print(f"    ERROR subiendo el video: {vid}")
    if str(vid) == str(vd["video_id"]):
        return print("    ERROR: subio el MISMO video que el modelo. No hay prueba.")
    print(f"\n    video {vid}")
    thumb = mod.miniatura(vid)
    if not thumb:
        return print("    ERROR: Meta no dio miniatura")

    historia = {"page_id": PAGINA, "video_data": {
        "video_id": vid, "image_url": thumb,
        "title": vd["title"], "message": texto,
        "link_description": vd.get("link_description"),
        "call_to_action": vd["call_to_action"]}}
    campos = {"name": NOMBRE, "url_tags": tags,
              "degrees_of_freedom_spec": json.dumps(mod.automatizaciones())}

    con_ig = dict(historia); con_ig["instagram_user_id"] = IG
    ok, cre = meta("POST", f"{ACT}/adcreatives",
                   {**campos, "object_story_spec": json.dumps(con_ig)})
    ident = "studylab.ok"
    if not ok:
        ok, cre = meta("POST", f"{ACT}/adcreatives",
                       {**campos, "object_story_spec": json.dumps(historia)})
        # OJO CON ESTA ETIQUETA. Dice que el POST con `instagram_user_id`
        # fallo -- la cuenta publicitaria no tiene asignada la cuenta de
        # Instagram y el token no tiene `business_management`. NO dice que el
        # anuncio se quede sin perfil: Meta hereda el de la pagina cuando
        # termina de procesar el creativo, y los cinco anuncios creados el
        # 12/11 terminaron con 17841437509345305, el mismo que el que vende.
        # Lo que contesta esto de verdad es `auditoria-maths.py`, releyendo el
        # creativo un rato despues. Yo informe «falta la identidad» tres veces
        # leyendo esta etiqueta en vez de releer el anuncio.
        ident = "no se pudo FIJAR por API"
    if not ok:
        return print(f"    ERROR creativo: {cre}")

    ok, ad = meta("POST", f"{ACT}/ads", {
        "name": NOMBRE, "adset_id": CONJUNTO,
        "creative": json.dumps({"creative_id": cre["id"]}), "status": "PAUSED"})
    if not ok:
        return print(f"    ERROR anuncio: {ad}")
    print(f"\n    anuncio {ad['id']}  PAUSADO  ({ident})")
    print("    No cambia nada de lo que corre hoy hasta que se prenda.\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--crear", action="store_true")
    main(ensayo=not ap.parse_args().crear)
