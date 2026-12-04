#!/usr/bin/env python3
"""4º anuncio para «ZA | CBO | Maths Illustrated | 2026-11». PAUSADO.

EL DIAGNOSTICO, MEDIDO EL 12/11/2026. De las campanias con gasto, esta es la
peor posicionada: 39,34 USD, 8 checkouts iniciados y CERO ventas (0,00x),
contra 1,65x de la britanica.

    campania                        gasto    CPM   CTR  chk  ped     x
    UK | CBO | Maths Illustrated   256,43  20,30  4,19   57   15  1,65
    ZA | CBO | Maths Illustrated    39,34   2,52  1,40    8    0  0,00

CERO DE OCHO NO PRUEBA QUE ESTE ROTA. Al 26 % de checkout-a-venta del Reino
Unido, 0 de 8 pasa el 12 % de las veces por azar. No alcanza para condenarla y
no se toca el presupuesto por esto. Lo que SI esta medido es otra cosa:

LOS TRES ANUNCIOS DE ZA SON EL MISMO ANUNCIO. Los tres usan el video
1417398977085952 (`maths-4-za`) y EXACTAMENTE el mismo cuerpo; lo unico que
cambia es el titular. Sudafrica probo un creativo, no tres -- y nunca probo el
unico que vende: las 15 ventas de Maths llevan todas el mismo utm_content,
`04-reel1-el-libro` (video 1859460591912405).

LA HIPOTESIS QUE NUNCA SE PROBO. `MATHS4` se construyo a proposito para probar
si abrir EN UNA PAGINA gana a abrir EN LA TAPA. Esa prueba nunca ocurrio:
`maths-4` no corrio en el Reino Unido y `maths-1` no corrio en Sudafrica, asi
que la unica comparacion que existe mezcla creativo con pais -- CPM de 2,52
contra 20,30, subastas que no se parecen en nada. Este anuncio pone el
creativo de la tapa EN EL MISMO conjunto, con el mismo publico y el mismo
presupuesto, y recien ahi la comparacion dice algo.

EL CREATIVO NO COSTO NADA: `MATHS1_ZA` es `MATHS1` con el renglon del cierre
cambiado, igual que las otras variantes por pais. Mismas paginas, misma voz,
misma musica. Lo unico nuevo es el cierre y el cuerpo.

EL CIERRE. `maths-1` es organico y termina en «Link in bio», que en un anuncio
pago con boton promete algo que no esta. El render nuevo dice
«R299.99 · 95 pages · 30-day guarantee».

CADA AFIRMACION DEL CUERPO, VERIFICADA EL 12/11/2026:
  - R299,99 ....... `product_prices` (ZAR, maths-illustrated) Y la landing
                    viva con ?preview=1&pais=ZA. Los dos dicen R299.99.
  - 95 paginas .... PyMuPDF sobre el PDF que ENTREGA el bucket: page_count 95.
  - 36 conceptos .. el mapa de la pagina 4 del PDF: 22 marcas P1 + 14 P2 = 36.
  - «un spread cada uno, la idea a la izquierda, el dibujo y una comprobacion
    resuelta a la derecha» ....... texto literal de la landing.
  - «escrito para el syllabus NSC primero» ..... texto literal de la landing.
  - los cuatro ganchos (porcentaje inverso, los tres metodos de la cuadratica,
    de donde salen seno y coseno, la cuerda que se vuelve derivada) son las
    CUATRO paginas que se ven en el video. Se miraron los fotogramas.

LO QUE NO DICE, Y POR QUE. No dice «no es para Mathematical Literacy»: seria
el filtro natural en Sudafrica, pero la landing NO lo dice en ningun lado y un
anuncio no puede prometer un filtro que la pagina no tiene.

QUEDA PAUSADO. El interruptor lo da Bruno.

Uso:
    python3 anuncio-za-tapa.py            # ensayo
    python3 anuncio-za-tapa.py --crear    # lo crea PAUSADO
"""
import argparse, importlib.util, json, pathlib, sys

RAIZ = pathlib.Path(__file__).parent
VIDEO = RAIZ.parent / "physicstudylab-videos/out/maths-1-za.mp4"
CONJUNTO = "120248376704050519"      # «ZA | Broad», el que ya corre
DESTINO = "https://www.physicsstudylab.com/maths"
NOMBRE = "04-maths1-tapa"            # viaja en la URL: sin emoji ni espacios
VIDEO_YA = "4849957221905125"        # ya subido el 12/11; no se vuelve a subir

# SIN ESTO LA VENTA NO SE PUEDE ATRIBUIR. Los anuncios britanicos llevan
# `utm_content={{ad.name}}` y por eso se sabe que las 15 ventas de Maths las
# hizo `04-reel1-el-libro`. Los tres anuncios de ZA que corren llevan
# `url_tags: None`: si venden, la venta llega sin remitente. No se noto antes
# porque Sudafrica vendio cero. Este si las lleva -- y es justamente el
# anuncio que existe para contestar cual creativo funciona.
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=maths_za_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

TITULO = "36 concepts, each one drawn 📐"
PIE = "Written for NSC Mathematics — Paper 1 and Paper 2."

CUERPO = """Every maths topic you are examined on, drawn instead of described.

36 concepts. Each one gets its own spread: the idea on the left, the drawing and a worked check on the right. Why 20% off and 20% back on does not return you to the start. Which of the three ways to solve a quadratic is faster. Where sine and cosine actually come from. How a chord between two points turns into the derivative.

Written for the NSC syllabus first. Page 4 of the book is a map that gives, concept by concept, which paper it answers to — Paper 1 or Paper 2.

95 pages, A4, made to be printed and written on. R299.99."""

# Lo que el cuerpo NO puede decir. Si alguna aparece, no se crea.
PROHIBIDO = ["Link in bio", "Mathematical Literacy", "£", "GCSE Foundation",
             "instant download", "limited time"]

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta, ACT, PAGINA, IG = mod.meta, mod.ACT, mod.PAGINA, mod.IG


def main(ensayo):
    malas = [x for x in PROHIBIDO
             if x.lower() in (CUERPO + TITULO + PIE).lower()]
    if malas:
        sys.exit(f"  NO lo creo: el texto dice {malas}")
    if not VIDEO.exists():
        sys.exit(f"  NO lo creo: falta el render {VIDEO}")

    print(f"\n### {NOMBRE}")
    print(f"    conjunto {CONJUNTO}  ·  {VIDEO.name}  "
          f"({VIDEO.stat().st_size/1e6:.2f} MB)")
    print(f"    titulo: {TITULO}")
    print(f"    pie:    {PIE}")
    print(f"    {len(CUERPO)} caracteres · dice R299.99: {'R299.99' in CUERPO}")
    print(f"    utm: {TAGS}")
    print(f"    prohibidas presentes: ninguna de {len(PROHIBIDO)}")
    if ensayo:
        return print("\n    [ensayo: no se escribio nada]\n")

    if VIDEO_YA:
        vid = VIDEO_YA
        print(f"    video {vid} (ya estaba subido, no se vuelve a subir)")
    else:
        ok, vid = mod.subir_video(VIDEO)
        if not ok:
            return print(f"    ERROR subiendo el video: {vid}")
        print(f"    video {vid}")
    thumb = mod.miniatura(vid)
    if not thumb:
        return print("    ERROR: Meta no dio miniatura")

    historia = {"page_id": PAGINA, "video_data": {
        "video_id": vid, "image_url": thumb, "title": TITULO,
        "message": CUERPO, "link_description": PIE,
        "call_to_action": {"type": "SEE_DETAILS", "value": {"link": DESTINO}}}}
    campos = {"name": NOMBRE, "url_tags": TAGS,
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
