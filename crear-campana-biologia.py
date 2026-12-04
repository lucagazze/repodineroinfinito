#!/usr/bin/env python3
"""La campania britanica de Biology Illustrated. TODO PAUSADO.

QUE CREA: una campania, UN conjunto y TRES anuncios -- `bio-1-el-libro`,
`bio-2-el-cableado` y `bio-3-herencia` -- los tres en el mismo conjunto, mismo
publico y mismo presupuesto, cada uno con su propio texto.

POR QUE LOS TRES EN UN SOLO CONJUNTO. Sudafrica corrio tres anuncios que eran
EL MISMO video con el titular cambiado: probo un creativo, no tres. Aqui los
tres videos son distintos y el texto de cada uno nombra LAS PAGINAS DE SU
PROPIO VIDEO, asi que lo que se compara es creativo contra creativo con la
subasta controlada. Y `bio-1` abre en la TAPA mientras `bio-2` y `bio-3` abren
EN UNA PAGINA: esa hipotesis nunca se probo limpia en maths, porque `maths-4` y
`maths-1` nunca corrieron en el mismo pais.

EL FORMATO DEL TEXTO ES EL DE `04-reel1-el-libro`, leido de Meta el 27/11/2026.
Es el unico creativo de la cuenta con ventas atribuidas (15). Cuatro parrafos
en el mismo orden: la promesa, el recorrido con los ganchos de ESE video, para
quien es y para quien no, y el formato con el precio.

EL PRECIO QUE SE IMPRIME ES EL QUE COBRA LA TARJETA. £20,40 = £17,00 + £3,40 de
IVA, verificado contra el checkout. El neto no aparece en ningun lado: es
exactamente el error que hizo perder pauta en la tienda de fisica.

SIN PIXEL NO SE CREA NADA. Un conjunto optimizado a compra necesita
`promoted_object.pixel_id`, y biologia no tiene pixel propio. Colgarlo del de
fisica NO da error en ninguna parte: las compras de biologia se le reportan a
fisica y no te enteras hasta mirar las cifras. Asi que este script LEE la base
y se niega si el embudo `biology-illustrated` no tiene el suyo. Los pixeles se
crean SOLO por interfaz: una cuenta posee un solo pixel y cada acuerdo de uso
compartido se pide aparte.

Uso:
    python3 crear-campana-biologia.py              # ensayo: no escribe nada
    python3 crear-campana-biologia.py --crear      # lo crea, PAUSADO
"""
import argparse, importlib.util, json, pathlib, sys

RAIZ = pathlib.Path(__file__).parent
VIDEOS = RAIZ.parent / "physicstudylab-videos" / "out"
DESTINO = "https://www.physicsstudylab.com/biology"
EMBUDO = "biology-illustrated"
CAMPANIA = "UK | Biology Study Lab | Biology Illustrated"
PRESUPUESTO = 30          # USD/dia, lo pidio Bruno
PAISES = ["GB"]
EDAD = (18, 65)

# LO QUE YA EXISTE, PARA NO DUPLICARLO.
#
# La campania y los tres creativos se crearon el 27/11 cuando todavia no habia
# pixel: el script hizo la mitad que se podia. Correrlo de nuevo sin esto haria
# una SEGUNDA campania con el mismo nombre y subiria los tres videos otra vez.
# Una campania duplicada no da error en ningun lado: las dos salen en el panel
# y el gasto queda partido.
CAMPANIA_YA = "120248627868280519"
CREATIVOS_YA = {
    "bio-1-el-libro":    "1098269263246369",
    "bio-2-el-cableado": "1894701525058474",
    "bio-3-herencia":    "1170774132058079",
}

TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=biology_uk_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

# EL PIE NO LLEVA EL CODIGO DE LA ESPECIFICACION (28/11/2026, Bruno: «me
# gustaria que sea mas generico, sino es un nicho muy chico»). «AQA GCSE
# Biology 8461» en el gancho filtra a todo el que no es de AQA antes de leer
# una linea. La biologia es la misma en todos los boards -- lo dice la propia
# landing, «the biology carries over, the map does not» -- asi que AQA baja al
# tercer parrafo, que es donde se declara lo que NO viaja.
# EL PUBLICO NO ES UN EXAMEN (28/11/2026, Bruno: «no quiero que sea un examen
# el material, quiero que sea una tematica... para entusiastas en la materia»).
#
# QUE CAMBIA: el gancho ya no promete cobertura de un temario sino las propias
# preguntas de biologia, que es lo que el libro contesta igual. El tercer
# parrafo deja de ser una salvedad de boards y pasa a declarar lo que el lector
# va a VER: las paginas estan etiquetadas con la seccion del programa de AQA.
# Eso no se puede esconder -- esta impreso en cada hoja y se ve en el video --
# asi que se dice de frente y se convierte en lo que es: util si rendis, se
# ignora si no.
#
# LO QUE NO SE TOCA: el precio que cobra la tarjeta y el recuento de paginas.
PIE = "136 illustrated pages, A4, delivered by email."

PROMESA = "Biology, drawn instead of described. One page, one question, one drawing."

SALVEDAD = ("Each page is labelled with the section of the AQA GCSE specification it "
            "answers, and there is a map of them at the back. Useful if you are sitting "
            "it. Ignorable if you are just here for the biology.")
FORMATO = "136 pages, A4, made to be printed and written on. £20.40."

ANUNCIOS = [
    dict(
        clave="bio-1-el-libro",
        video="bio-1.mp4",
        titulo="Biology, drawn instead of described",
        recorrido=(
            "A plant cell beside an animal cell, carrying only the parts that matter. "
            "Why an enzyme fits one substrate and nothing else — and what happens to "
            "that fit when it gets too hot. What the bend in a photosynthesis curve is "
            "telling you about which ingredient ran out first. Where the two types of "
            "diabetes actually differ: one is a sender fault, the other a reader fault."),
    ),
    dict(
        clave="bio-2-el-cableado",
        video="bio-2.mp4",
        titulo="How a body is actually wired",
        recorrido=(
            "Why a reflex never reaches the conscious part of your brain, and why that "
            "is the point. Why two of the three ways across a cell membrane are free "
            "and the third one has to be paid for. Why the heart runs two circuits "
            "rather than one. And the four barriers that stop a pathogen before your "
            "immune system is ever asked to deal with it."),
    ),
    dict(
        clave="bio-3-herencia",
        video="bio-3.mp4",
        titulo="What gets passed on, and how",
        recorrido=(
            "Two carriers of the same recessive allele, and the one square in four "
            "where it shows. What meiosis actually does, in four steps. Why a dominant "
            "allele needs one copy and a recessive one needs two. What selective "
            "breeding changes, and what genetic engineering brings in from another "
            "organism altogether. And why chemistry gave classification a top level "
            "that Linnaeus never had."),
    ),
]

# Si alguna de estas aparece en un texto, no se crea NADA.
#   «Link in bio»     -> es pago y lleva boton: el clic cae en la landing
#   «£17»             -> el neto; lo que se cobra es £20,40
#   «A-level»         -> la propia landing dice que NO lo cubre
#   «most people»     -> los reels explican, no toman examen
#   «instant»/«limited time» -> promesas que la pagina no hace
PROHIBIDO = ["link in bio", "£17", "a-level", "a level", "most people get",
             "limited time", "instant download", "8464", "trilogy",
             "2027", "reviews", "students say"]

# EL GANCHO NO PUEDE SER UN EXAMEN. Los dos primeros parrafos, el titulo y el
# pie se leen antes que nada: si ahi aparece el examen, el entusiasta se va
# aunque el resto le hable a el. En el TERCER parrafo si va, porque ahi se
# declara lo que el libro trae impreso.
PROHIBIDO_EN_EL_GANCHO = ["aqa", "gcse", "8461", "specification", "syllabus",
                          "exam", "examined", "marks", "tier", "paper 1", "paper 2"]


def con_identidad(campos, historia):
    """Crea el creativo con la identidad de @studylab.ok, o sin ella.

    DONDE VA `instagram_user_id`: A NIVEL DE CREATIVO, no dentro de
    `object_story_spec`. Lo comprobe el 27/11/2026 leyendo el creativo del
    anuncio que vende (1100377052968647): lo lleva arriba y `None` adentro.
    Puesto adentro, Meta lo ignora o rebota, y el creativo queda sin identidad
    sin que nadie se entere.

    QUE PASA HOY: la cuenta publicitaria NO tiene acceso a esa cuenta de
    Instagram -- «La cuenta publicitaria no tiene acceso a esta cuenta de
    Instagram» -- porque la pagina pertenece al portfolio algoritmia_desarrollos.
    Eso se arregla por INTERFAZ (Configuracion del negocio -> cuentas de
    Instagram -> asignar la cuenta publicitaria), nunca por API. Mientras no
    este, el anuncio corre igual pero Meta deriva la identidad de la pagina:
    en Instagram no aparece como @studylab.ok.
    """
    ok, cre = meta("POST", f"{ACT}/adcreatives",
                   {**campos, "instagram_user_id": IG,
                    "object_story_spec": json.dumps(historia)})
    if ok:
        return True, cre, "studylab.ok"
    ok, cre = meta("POST", f"{ACT}/adcreatives",
                   {**campos, "object_story_spec": json.dumps(historia)})
    return ok, cre, "SIN IDENTIDAD DE INSTAGRAM"


def cuerpo(a):
    return "\n\n".join([PROMESA, a["recorrido"], SALVEDAD, FORMATO])


def pixel_de_biologia():
    """El pixel del embudo de biologia, o None. Lee la base, no adivina."""
    filas = SB("GET", f"funnels?slug=eq.{EMBUDO}&select=pixel_ids,active")
    if not filas:
        sys.exit(f"  NO lo creo: no existe el embudo {EMBUDO}")
    ids = filas[0].get("pixel_ids") or []
    if not ids:
        return None
    px = SB("GET", f"pixels?id=eq.{ids[0]}&select=pixel_id,name")
    return px[0] if px else None


def main(ensayo):
    malas = []
    for a in ANUNCIOS:
        texto = (cuerpo(a) + a["titulo"] + PIE).lower()
        malas += [f'{a["clave"]}: «{x}»' for x in PROHIBIDO if x in texto]
        parrafos = cuerpo(a).split("\n\n")
        gancho = (parrafos[0] + parrafos[1] + a["titulo"] + PIE).lower()
        malas += [f'{a["clave"]}: «{x}» en el gancho'
                  for x in PROHIBIDO_EN_EL_GANCHO if x in gancho]
    if malas:
        sys.exit("  NO lo creo: el texto dice " + ", ".join(malas))

    for a in ANUNCIOS:
        if not (VIDEOS / a["video"]).exists():
            sys.exit(f'  NO lo creo: falta el render {VIDEOS / a["video"]}')

    px = pixel_de_biologia()

    # SIN PIXEL SE HACE LA MITAD, NO NADA.
    #
    # Lo que SI se puede dejar hecho: la campania (no lleva pixel), los tres
    # videos subidos y los tres creativos armados. Es la parte lenta.
    #
    # Lo que NO: el conjunto. Un conjunto optimizado a compra necesita
    # `promoted_object.pixel_id` Y ESE CAMPO NO SE PUEDE PARCHEAR DESPUES --
    # un PATCH rebota. O sea que un conjunto creado ahora con otra
    # optimizacion habria que BORRARLO y rehacerlo, no corregirlo. Y colgarlo
    # del pixel de fisica no da error en ninguna parte: las compras de
    # biologia se le reportan a fisica y no te enteras hasta mirar las cifras.
    parcial = px is None

    print(f"\n### {CAMPANIA}")
    if parcial:
        print("    pixel      NO HAY. Se crea la campania y los creativos;")
        print("               el conjunto y los anuncios quedan para despues.")
    else:
        print(f"    pixel      {px['pixel_id']}  ({px['name']})")
    print(f"    pais {','.join(PAISES)} · {EDAD[0]}-{EDAD[1]} · ${PRESUPUESTO}/dia · PAUSADO")
    print(f"    destino    {DESTINO}")
    print(f"    pie        {PIE}")
    for a in ANUNCIOS:
        c = cuerpo(a)
        print(f"\n    · {a['clave']}  ({a['video']})")
        print(f"      titulo   {a['titulo']}")
        print(f"      cuerpo   {len(c)} caracteres, {c.count(chr(10)+chr(10))+1} parrafos")
        print(f"      precio   dice £20.40: {'£20.40' in c}")
    if ensayo:
        return print("\n    [ensayo: no se escribio nada]")

    if CAMPANIA_YA:
        ok, c = meta("GET", CAMPANIA_YA, {"fields": "name,status,daily_budget"})
        if not ok:
            return print(f"    ERROR: no pude leer la campania {CAMPANIA_YA}: {c}")
        print(f"\n    campania {CAMPANIA_YA}  (ya existia: «{c['name']}», "
              f"{c['status']}, ${int(c['daily_budget'])/100:.0f}/dia)")
        camp = {"id": CAMPANIA_YA}
        ok, s = meta("GET", f"{CAMPANIA_YA}/adsets", {"fields": "id,name", "limit": 5})
        if ok and s.get("data"):
            return print("    YA TIENE CONJUNTO: " +
                         ", ".join(f"{x['id']} «{x['name']}»" for x in s["data"]) +
                         "\n    No creo otro. Para rehacerlo hay que borrarlo primero.")
    else:
        ok, camp = meta("POST", f"{ACT}/campaigns", {
            "name": CAMPANIA, "objective": "OUTCOME_SALES", "status": "PAUSED",
            "special_ad_categories": "[]", "buying_type": "AUCTION",
            "daily_budget": PRESUPUESTO * 100,
            "bid_strategy": "LOWEST_COST_WITHOUT_CAP"})
        if not ok:
            return print(f"    ERROR campania: {camp}")
        print(f"\n    campania {camp['id']}")

    if parcial:
        dof = automatizaciones()
        for a in ANUNCIOS:
            ok, vid = subir_video(VIDEOS / a["video"])
            if not ok:
                print(f"    ERROR subiendo {a['video']}: {vid}"); continue
            thumb = miniatura(vid)
            if not thumb:
                print(f"    ERROR: sin miniatura para {a['video']}"); continue
            historia = {"page_id": PAGINA, "video_data": {
                "video_id": vid, "image_url": thumb, "title": a["titulo"],
                "message": cuerpo(a), "link_description": PIE,
                "call_to_action": {"type": "SEE_DETAILS", "value": {"link": DESTINO}}}}
            campos = {"name": f"{a['clave']} | creativo", "url_tags": TAGS}
            if dof:
                campos["degrees_of_freedom_spec"] = json.dumps(dof)
            ok, cre, ident = con_identidad(campos, historia)
            print(f"    creativo {cre['id'] if ok else cre}  {a['clave']}  ({ident})")
        print("\n    FALTA: el pixel de biologia. Despues de cargarlo, este mismo")
        print("    script con --crear arma el conjunto y los tres anuncios.")
        return

    ok, adset = meta("POST", f"{ACT}/adsets", {
        "name": "GB | Broad", "campaign_id": camp["id"], "status": "PAUSED",
        "billing_event": "IMPRESSIONS", "optimization_goal": "OFFSITE_CONVERSIONS",
        "attribution_spec": json.dumps([
            {"event_type": "CLICK_THROUGH", "window_days": 7},
            {"event_type": "VIEW_THROUGH", "window_days": 1}]),
        "promoted_object": json.dumps({
            "pixel_id": px["pixel_id"], "custom_event_type": "PURCHASE"}),
        "targeting": json.dumps({
            "geo_locations": {"countries": PAISES},
            "age_min": EDAD[0], "age_max": EDAD[1],
            "targeting_automation": {"advantage_audience": 0}})})
    if not ok:
        return print(f"    ERROR conjunto: {adset}")
    print(f"    conjunto {adset['id']}")

    dof = automatizaciones()
    for a in ANUNCIOS:
        if a["clave"] in CREATIVOS_YA:          # creativo ya armado: no se resube
            cid = CREATIVOS_YA[a["clave"]]
            ok, ad = meta("POST", f"{ACT}/ads", {
                "name": a["clave"], "adset_id": adset["id"],
                "creative": json.dumps({"creative_id": cid}), "status": "PAUSED"})
            print(f"    anuncio  {ad['id'] if ok else ad}  {a['clave']}  "
                  f"(creativo {cid}, ya subido)")
            continue
        ok, vid = subir_video(VIDEOS / a["video"])
        if not ok:
            print(f"    ERROR subiendo {a['video']}: {vid}"); continue
        thumb = miniatura(vid)
        if not thumb:
            print(f"    ERROR: sin miniatura para {a['video']}; el creativo se rechaza")
            continue
        historia = {"page_id": PAGINA, "video_data": {
            "video_id": vid, "image_url": thumb, "title": a["titulo"],
            "message": cuerpo(a), "link_description": PIE,
            "call_to_action": {"type": "SEE_DETAILS", "value": {"link": DESTINO}}}}
        campos = {"name": f"{a['clave']} | creativo", "url_tags": TAGS}
        if dof:
            campos["degrees_of_freedom_spec"] = json.dumps(dof)
        ok, cre, ident = con_identidad(campos, historia)
        if not ok:
            print(f"    ERROR creativo {a['clave']}: {cre}"); continue
        ok, ad = meta("POST", f"{ACT}/ads", {
            "name": a["clave"], "adset_id": adset["id"],
            "creative": json.dumps({"creative_id": cre["id"]}), "status": "PAUSED"})
        print(f"    anuncio  {ad['id'] if ok else ad}  {a['clave']}  ({ident})")

    print("\n    TODO PAUSADO. El interruptor lo da Bruno.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--crear", action="store_true", help="escribe en Meta; sin esto solo muestra")
    args = ap.parse_args()

    _spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
    _mod = importlib.util.module_from_spec(_spec)
    _a = sys.argv[:]; sys.argv = ["x", "--listar"]
    try: _spec.loader.exec_module(_mod)
    except SystemExit: pass
    sys.argv = _a
    meta, ACT, PAGINA, IG = _mod.meta, _mod.ACT, _mod.PAGINA, _mod.IG
    subir_video, miniatura, automatizaciones = (_mod.subir_video, _mod.miniatura,
                                                _mod.automatizaciones)
    SB = _mod.supabase if hasattr(_mod, "supabase") else None
    if SB is None:
        _s2 = importlib.util.spec_from_file_location("p", RAIZ / "crear-pixel-107.py")
        _m2 = importlib.util.module_from_spec(_s2)
        _a = sys.argv[:]; sys.argv = ["x", "--ver"]
        try: _s2.loader.exec_module(_m2)
        except SystemExit: pass
        sys.argv = _a
        SB = _m2.supabase
    main(ensayo=not args.crear)
