#!/usr/bin/env python3
"""Los tres anuncios de Sudafrica, de nuevo, CON ETIQUETAS. PAUSADOS.

EL DEFECTO. Los tres anuncios que corren en «ZA | Broad | pixel Maths» tienen
`url_tags: None`. Los britanicos llevan
`utm_content={{ad.name}}`, y por eso se sabe que las 15 ventas de Maths las
hizo `04-reel1-el-libro`. En Sudafrica, si alguno vende, la venta llega sin
remitente: no se va a poder decir cual de los cuatro anuncios la hizo. No se
noto antes porque ZA vendio cero -- no habia nada que atribuir mal.

POR QUE HAY QUE REHACERLOS Y NO ALCANZA CON EDITARLOS. `url_tags` vive en el
creativo, y el creativo no se edita: Meta devuelve
«HTTP 400 — Invalid parameter … (4102413423396840)» cuando se intenta. Probado
hoy sobre el anuncio nuevo. La unica via es un creativo nuevo.

NO TOCA LOS QUE CORREN. Los tres originales quedan ACTIVOS y como estan; estos
tres nacen PAUSADOS al lado. El cambio lo hace Bruno: prender estos tres y
pausar los tres viejos, en el mismo momento, para no duplicar el mismo anuncio
compitiendo contra si mismo en la subasta.

LO QUE SE COPIA, Y DE DONDE. El cuerpo, el titulo, el pie, el boton y el
destino se LEEN de cada anuncio original y se copian tal cual -- no se
transcriben. Asi el reemplazo es el mismo anuncio y no una version nueva con
otra redaccion: lo unico que cambia es que ahora se puede medir.

EL VIDEO TAMPOCO SE VUELVE A SUBIR: los tres usan 1417398977085952
(`maths-4-za`), el que ya esta subido y aprobado, asi que conservan su
historial de entrega.

LOS NOMBRES CAMBIAN, Y ES A PROPOSITO. El nombre viaja DENTRO de la URL como
`utm_content`: «3 · 95 pages of maths you can look at 📐» llega a la base
percent-encodeado e ilegible. Los nuevos son slugs como los britanicos. El
`maths4` del medio dice que video usan, que es lo que los separa de
`04-maths1-tapa`.

Uso:
    python3 anuncios-za-utm.py            # ensayo
    python3 anuncios-za-utm.py --crear    # los crea PAUSADOS
"""
import argparse, hashlib, importlib.util, json, pathlib, sys, time

RAIZ = pathlib.Path(__file__).parent
CONJUNTO = "120248376704050519"       # «ZA | Broad | pixel Maths»
VIDEO = "1417398977085952"            # `maths-4-za`, ya subido y aprobado
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=maths_za_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

# original -> nombre nuevo, apto para viajar en una URL
COPIAS = [
    ("120248376705150519", "01-maths4-syllabus"),
    ("120248376704540519", "02-maths4-papers"),
    ("120248376704990519", "03-maths4-95-paginas"),
]

# Lo que ninguno puede decir. Si aparece alguna, no se crea ninguno.
PROHIBIDO = ["Link in bio", "Mathematical Literacy", "£", "GCSE Foundation",
             "instant download", "limited time", "page 64"]
# Lo que todos tienen que decir, o el original cambio y hay que mirarlo.
# Se busca en el texto ENTERO -- cuerpo, titulo y pie -- porque en estos tres
# el precio no esta en el cuerpo sino en el `link_description`:
# «R299.99 · instant PDF · 30-day guarantee».
ESPERADO = ["R299.99", "95 pages", "NSC"]

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta, ACT, PAGINA, IG = mod.meta, mod.ACT, mod.PAGINA, mod.IG

NUEVOS, SIN_IDENTIDAD = [], []


def main(ensayo):
    leidos = []
    for viejo, nombre in COPIAS:
        ok, d = meta("GET", viejo, {"fields": "name,status,effective_status,"
                                    "creative{url_tags,object_story_spec}"})
        if not ok:
            sys.exit(f"  no pude leer {viejo}: {d}")
        vd = (d["creative"]["object_story_spec"] or {}).get("video_data") or {}
        texto = "\n".join([vd.get("message", "") or "", vd.get("title", "") or "",
                           vd.get("link_description", "") or ""])

        if d["status"] != "ACTIVE":
            sys.exit(f"  NO los creo: {d['name']} esta {d['status']}, "
                     f"esperaba ACTIVE. Algo cambio y hay que mirarlo.")
        if vd.get("video_id") != VIDEO:
            sys.exit(f"  NO los creo: {d['name']} usa el video "
                     f"{vd.get('video_id')}, no {VIDEO}.")
        if d["creative"].get("url_tags"):
            sys.exit(f"  NO los creo: {d['name']} YA tiene etiquetas "
                     f"({d['creative']['url_tags']!r}). Esto ya se hizo.")
        malas = [x for x in PROHIBIDO if x.lower() in texto.lower()]
        faltan = [x for x in ESPERADO if x not in texto]
        if malas:
            sys.exit(f"  NO los creo: {d['name']} dice {malas}")
        if faltan:
            sys.exit(f"  NO los creo: a {d['name']} le faltan {faltan}")
        leidos.append((d, vd, nombre))

    print(f"\n### tres copias con etiquetas  ·  conjunto {CONJUNTO}")
    print(f"    video {VIDEO} para los tres, ya subido: no se vuelve a subir")
    print(f"    utm   {TAGS}\n")
    for d, vd, nombre in leidos:
        print(f"    {nombre:<22} <- {d['name']}")
        print(f"    {'':22}    titulo {vd['title']!r}")
        print(f"    {'':22}    cuerpo {len(vd['message'])} car · "
              f"sha {hashlib.sha256(vd['message'].encode()).hexdigest()[:12]}")
        print(f"    {'':22}    pie    {vd.get('link_description')!r}")
    if ensayo:
        return print("\n    [ensayo: no se escribio nada]\n")

    thumb = mod.miniatura(VIDEO)
    if not thumb:
        return print("    ERROR: Meta no dio miniatura")
    dof = json.dumps(mod.automatizaciones())

    print()
    for d, vd, nombre in leidos:
        historia = {"page_id": PAGINA, "video_data": {
            "video_id": VIDEO, "image_url": thumb,
            "title": vd["title"], "message": vd["message"],
            "link_description": vd.get("link_description"),
            "call_to_action": vd["call_to_action"]}}
        campos = {"name": nombre, "url_tags": TAGS, "degrees_of_freedom_spec": dof}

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
            print(f"    ERROR creativo {nombre}: {cre}"); continue

        ok, ad = meta("POST", f"{ACT}/ads", {
            "name": nombre, "adset_id": CONJUNTO,
            "creative": json.dumps({"creative_id": cre["id"]}),
            "status": "PAUSED"})
        if not ok:
            print(f"    ERROR anuncio {nombre}: {ad}"); continue
        print(f"    {nombre:<22} {ad['id']}  PAUSADO  ({ident})")
        NUEVOS.append(ad["id"])
        if ident != "studylab.ok":
            SIN_IDENTIDAD.append(ad["id"])
        time.sleep(1)

    print("\n    Los tres originales siguen ACTIVOS y sin tocar.")
    print("    Al prender estos, pausar los tres viejos EN EL MISMO MOMENTO:")
    print("    si no, el mismo anuncio compite contra si mismo en la subasta.\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--crear", action="store_true")
    main(ensayo=not ap.parse_args().crear)
    if SIN_IDENTIDAD:
        print("  SIN PERFIL DE INSTAGRAM. Abrir el editor con estos ids:")
        print("  https://adsmanager.facebook.com/adsmanager/manage/ads/edit/standalone"
              "?act=4624146111239384&business_id=415991975921635"
              f"&selected_ad_ids={','.join(SIN_IDENTIDAD)}\n")
