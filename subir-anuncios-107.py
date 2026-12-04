#!/usr/bin/env python3
"""Sube los tres reels de The Part 107 Figure Book y deja todo PAUSADO.

Clon deliberado de subir-anuncios.py, no un refactor compartido: ese fichero ya
corrio contra la cuenta real y funciono, y lo ultimo que conviene en el camino
que crea objetos en una cuenta publicitaria es una abstraccion nueva estrenada
el mismo dia que la campania. Lo que cambia esta arriba, en constantes.

Por que pausados: un anuncio encendido gasta cada minuto, y las decisiones que
lo encienden -- presupuesto, paises, exclusiones -- cuestan plata antes de que
nadie mire. El interruptor lo da el duenio.

El token NO se pide ni se escribe: se lee cifrado de app_settings y se descifra
en memoria, igual que hace el servidor. Nunca se imprime.

  python3 subir-anuncios-107.py --validar   -> no crea NADA; le pide a Meta que
                                               valide la campania y el conjunto
  python3 subir-anuncios-107.py             -> sube todo, pausado
"""
import argparse, base64, json, os, pathlib, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request

RAIZ  = pathlib.Path(__file__).parent
GRAPH = "v21.0"
TIENDA = "physicsstudylab"
CHECKOUT = "part107-figure-book"

# EL PIXEL. El embudo part107-figure-book tiene pixel_ids vacio: hoy no dispara
# ninguno. Mientras siga asi, OPTIMIZAR POR COMPRA ES OPTIMIZAR POR UN EVENTO
# QUE NUNCA LLEGA, y la campania no puede aprender nada. Hay dos salidas y las
# dos son decision del duenio:
#   a) pixel propio de drones -> crearlo en Meta, registrarlo en `pixels`,
#      ponerlo en funnels.pixel_ids, y cargarle el token de CAPI con
#      conectar-pixel.py (ese token se tipea a ciegas y no pasa por aqui).
#   b) reusar el pixel compartido Physics/Finance 4633079520296335, que ya
#      tiene token -> funciona el mismo dia, pero mezcla el aprendizaje de
#      drones con el de fisica y finanzas en el mismo pixel.
# Hasta que este decidido, el script se niega a crear el conjunto.
PIXEL = "2386547428803448"   # Drone Study Lab, creado el 03/11/2026

DESTINO = "https://physicsstudylab.com/part107"

# --- lo que decide el duenio ---------------------------------------------------
PRESUPUESTO_DIARIO = 20          # USD. Finance arranco en 25; este es un mercado
                                 # nuevo y el primer test no necesita mas.
PAISES = ["US"]                  # el certificado es estadounidense y nada mas
EXCLUIR_COMPRADORES = True
EDADES = (21, 65)

# El tercer valor es el titular; el cuarto, el SEGUNDO del que se saca la
# miniatura. Se eligen mirando los fotogramas: el que mas dice sin reproducir
# el video. En estos tres el cierre no sirve de miniatura (es el abanico), asi
# que se toma una pagina del cuerpo.
VID = pathlib.Path.home() / "Documents/physicstudylab-videos/out"
VIDEOS = [
    ("metodo", VID / "p107-method.mp4",
     "Find, name, read, decide — in that order", 7.0),
    ("dentro", VID / "p107-inside.mp4",
     "109 pages on the one book the proctor hands you", 6.0),
    ("prueba", VID / "p107-proof.mp4",
     "No reviews. The proof is the document", 8.0),
]

# UN CUERPO POR PIEZA, no uno compartido. Tres creativos con el mismo texto no
# son tres anuncios: son el mismo anuncio con tres videos, y el informe no
# distingue si gano el video o gano la copia.
CUERPO = {
 "metodo":
    "Every entry in this book does the same four things: find the point, name "
    "what is drawn in the chart's own words, read the symbols and numbers at "
    "that point, then decide what it changes.\n\n"
    "The order is the lesson. Almost every wrong answer in chart reading comes "
    "from decoding a symbol near the marker instead of at it — a compass "
    "rose beside the point, an obstruction a mile away, the data block of the "
    "next airport along.\n\n"
    "The Part 107 Figure Book walks the figures the proctor hands you with that "
    "method: seventy-seven numbered points across sixteen sectional excerpts, "
    "three charts read by name, six airport figures, and all seven weather "
    "figures.\n\n"
    "109 pages. Exam preparation only — worked against the FAA testing "
    "supplement dated 2018, never a guide to current airspace.",
 "dentro":
    "What is inside: Legend 1 opened section by section at reading size. "
    "Airspace drawn first in cross-section, then as the tints and vignettes you "
    "actually meet. Seventy-seven numbered points across sixteen sectional "
    "excerpts, walked one at a time; the three charts that carry no markers "
    "walked by named feature, the way the test reaches them. The Chart "
    "Supplement entry field by field. Airport markings, signs and approach "
    "slope indicators. All seven weather figures — the coded report first, "
    "then the decode.\n\n"
    "What is not inside, said before you buy: Area IV of the certification "
    "standards — loading and performance, seven to eleven per cent of the "
    "test — is about your own aircraft, not about any figure. No figure in "
    "the proctor's book covers it and neither does this one. The book says so "
    "on its own last page.\n\n"
    "109 pages. Exam preparation only — never a guide to current airspace.",
 "prueba":
    "No reviews and no student numbers. The proof is the document.\n\n"
    "The figures are the FAA's own, from the Airman Knowledge Testing "
    "Supplement, reproduced with the agency's captions and notes intact and "
    "not redrawn, recoloured or relabelled. Every sectional excerpt keeps the "
    "note the FAA prints on it: \"Chart is not to scale and should not be used "
    "for navigation.\"\n\n"
    "Figure 76 carries no markers, so the question names the airport instead. "
    "The whole block is magenta, and that settles one thing before you read a "
    "word: no operating control tower. Then the Chart Supplement gives the same "
    "field again — eleven characters on the chart, forty lines in the "
    "supplement — and the two do not say the same things.\n\n"
    "Every figure in the book is listed against the knowledge code it answers, "
    "from FAA-S-ACS-10B, the standard the test is built from.\n\n"
    "109 pages. Exam preparation only — worked against the supplement "
    "dated 2018.",
}
DESCRIPCION = "109 pages · PDF · 30-day guarantee"


def entorno():
    env = {}
    for l in (RAIZ / ".env.local").read_text().splitlines():
        if "=" in l and not l.startswith("#"):
            k, v = l.split("=", 1); env[k] = v.strip()
    return env

E = entorno()


def supabase(metodo, ruta, cuerpo=None, prefer="return=representation"):
    req = urllib.request.Request(
        f"{E['SUPABASE_URL']}/rest/v1/{ruta}", method=metodo,
        data=json.dumps(cuerpo).encode() if cuerpo else None,
        headers={"apikey": E["SUPABASE_SERVICE_KEY"],
                 "authorization": f"Bearer {E['SUPABASE_SERVICE_KEY']}",
                 "content-type": "application/json", "prefer": prefer})
    with urllib.request.urlopen(req, timeout=60) as r:
        t = r.read().decode()
    return json.loads(t) if t.strip() else []


def descifrar(blob):
    """Mismo formato que src/lib/secrets.ts. El valor nunca se imprime."""
    js = r'''
const {createDecipheriv,createHash}=require("crypto");
const [v,iv,tag,body]=process.env.BLOB.split(".");
const key=createHash("sha256").update(process.env.SECRETS_KEY).digest();
const d=createDecipheriv("aes-256-gcm",key,Buffer.from(iv,"base64"));
d.setAuthTag(Buffer.from(tag,"base64"));
process.stdout.write(Buffer.concat([d.update(Buffer.from(body,"base64")),d.final()]).toString("utf8"));
'''
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True,
                       env={**os.environ, "SECRETS_KEY": E["SECRETS_KEY"], "BLOB": blob})
    if r.returncode:
        sys.exit("  no pude descifrar el token de Meta: " + r.stderr[:200])
    return r.stdout



def token_meta():
    fila = supabase("GET", "app_settings?key=eq.meta_connection&select=value")
    enc = (fila[0]["value"] if fila else {}).get("token_enc")
    if not enc:
        sys.exit("\n  No hay token de Meta. Corre conectar-ads.py primero.\n")
    return descifrar(enc)


TOKEN = None
ACT_GLOBAL = ""


def meta(metodo, ruta, params=None, archivo=None):
    """Una llamada a la Graph API. Devuelve (ok, dato|mensaje de error completo)."""
    params = dict(params or {})
    params["access_token"] = TOKEN
    url = f"https://graph.facebook.com/{GRAPH}/{ruta}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    elif archivo:
        lim = "----meta" + str(int(time.time()))
        cuerpo = bytearray()
        for k, v in params.items():
            cuerpo += (f"--{lim}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
        cuerpo += (f"--{lim}\r\nContent-Disposition: form-data; name=\"source\"; "
                   f"filename=\"{archivo.name}\"\r\nContent-Type: video/mp4\r\n\r\n").encode()
        cuerpo += archivo.read_bytes() + b"\r\n"
        cuerpo += f"--{lim}--\r\n".encode()
        req = urllib.request.Request(url, data=bytes(cuerpo), method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={lim}"})
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return True, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        crudo = e.read().decode(errors="replace")
        try:
            err = json.loads(crudo).get("error", {})
            partes = [f"HTTP {e.code}", err.get("message", "")]
            for k in ("error_user_title", "error_user_msg", "error_subcode"):
                if err.get(k): partes.append(f"{k}: {err[k]}")
            if err.get("error_data"): partes.append(f"error_data: {json.dumps(err['error_data'])[:400]}")
            return False, "\n       ".join(str(x) for x in partes if x)
        except Exception:
            return False, f"HTTP {e.code} — {crudo[:600]}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


FFMPEG = (pathlib.Path.home() /
          "Documents/physicstudylab-videos/node_modules/@remotion/compositor-darwin-arm64/ffmpeg")

def miniatura(ACT, ruta, segundo):
    """Un fotograma del propio reel, subido como imagen de anuncio.

    Meta rechaza un creativo de video sin miniatura (error 1443226). Se saca del
    video y no se genera aparte: lo que el espectador ve quieto tiene que ser un
    cuadro real de lo que va a ver en movimiento.
    """
    dst = pathlib.Path("/tmp") / f"mini-{ruta.stem}.jpg"
    subprocess.run([str(FFMPEG), "-y", "-ss", str(segundo), "-i", str(ruta),
                    "-frames:v", "1", "-q:v", "3", str(dst)],
                   capture_output=True,
                   env={**os.environ, "DYLD_LIBRARY_PATH": str(FFMPEG.parent)}, timeout=120)
    if not dst.exists():
        return None
    ok, d = meta("POST", f"{ACT}/adimages", {"bytes": base64.b64encode(dst.read_bytes()).decode()})
    if not ok:
        print(f"       miniatura: {d}"); return None
    imgs = d.get("images", {})
    return (list(imgs.values())[0] or {}).get("hash") if imgs else None


def cuenta():
    fila = supabase("GET", f"stores?slug=eq.{TIENDA}&select=meta_ad_account_id")
    act = fila[0]["meta_ad_account_id"]
    return "act_" + str(act).replace("act_", "")


NEGOCIO = "415991975921635"        # el portfolio «Bruno Gazze»

def pagina():
    """La pagina desde la que sale el anuncio. Se descubre, no se escribe a mano."""
    vias = [
        (f"{ACT_GLOBAL}/promote_pages", "las que esta cuenta publicitaria puede promocionar"),
        (f"{NEGOCIO}/client_pages",     "paginas compartidas con el negocio"),
        (f"{NEGOCIO}/owned_pages",      "paginas propias del negocio"),
        ("me/accounts",                 "paginas del usuario"),
    ]
    fijo = os.environ.get("PAGE_ID", "").strip()
    if fijo:
        ok, d = meta("GET", fijo, {"fields": "id,name"})
        if ok and d.get("id"):
            return d["id"], d.get("name", fijo)
        print(f"    (no pude leer la pagina {fijo}: {d})")
        return fijo, fijo
    for ruta, que in vias:
        ok, d = meta("GET", ruta, {"fields": "id,name"})
        paginas = (d or {}).get("data", []) if ok else []
        if paginas:
            print(f"    (encontrada en {que})")
            return paginas[0]["id"], paginas[0]["name"]
    sys.exit("""
  No pude descubrir la pagina sola. El token no tiene `business_management`,
  que es el permiso para LISTAR las paginas del negocio.

  El ID de una pagina es publico: business.facebook.com > Configuracion del
  negocio > Cuentas > Paginas, y debajo del nombre figura el identificador.

  Despues:   PAGE_ID=1234567890 python3 subir-anuncios-107.py --validar
""")


# ------------------------------------------------------------------ las piezas
def spec_campania():
    return {
        "name": "US | Drone Study Lab | Part 107 Figure Book",
        "objective": "OUTCOME_SALES",
        "status": "PAUSED",
        "special_ad_categories": json.dumps([]),
        "buying_type": "AUCTION",
        "is_adset_budget_sharing_enabled": "false",
    }


def spec_conjunto(campania_id, excluir=None):
    seg = {
        "geo_locations": {"countries": PAISES},
        "age_min": EDADES[0], "age_max": EDADES[1],
    }
    if excluir:
        seg["excluded_custom_audiences"] = [{"id": excluir}]
    return {
        "name": "US | 21-65 | compras",
        "campaign_id": campania_id,
        "daily_budget": PRESUPUESTO_DIARIO * 100,
        "billing_event": "IMPRESSIONS",
        "optimization_goal": "OFFSITE_CONVERSIONS",
        "bid_strategy": "LOWEST_COST_WITHOUT_CAP",
        "promoted_object": json.dumps({"pixel_id": PIXEL, "custom_event_type": "PURCHASE"}),
        "targeting": json.dumps(seg),
        "status": "PAUSED",
    }


def revisiones_previas():
    """Lo que tiene que ser cierto antes de crear objetos en la cuenta.

    Ninguna de estas tres cosas la puede arreglar este script, y las tres
    convierten la campania en gasto sin retorno si se encienden como estan. Se
    comprueban aqui y no en la cabeza de nadie.
    """
    problemas = []
    if not PIXEL:
        problemas.append(
            "PIXEL esta vacio. Sin pixel no hay por que optimizar: ver la nota "
            "arriba del fichero y decidir entre pixel propio o el compartido.")

    fila = supabase("GET", f"funnels?slug=eq.{CHECKOUT}&select=id,active,pixel_ids,main_product_id")
    if not fila:
        problemas.append(f"no existe el embudo «{CHECKOUT}».")
    else:
        f = fila[0]
        if not f["active"]:
            problemas.append(f"el embudo «{CHECKOUT}» esta inactivo: el checkout da 404.")
        if not (f["pixel_ids"] or []):
            problemas.append(
                f"el embudo «{CHECKOUT}» no tiene ningun pixel en pixel_ids: "
                "la compra no se va a reportar a Meta por ninguna via.")
    # EL PRODUCTO PRINCIPAL VIVE EN funnels.main_product_id, NO EN funnel_items.
    # La primera version de este chequeo buscaba un funnel_items.role = "main" y
    # denunciaba que faltaba el producto principal. Ese rol NO EXISTE en este
    # esquema -- funnel_items solo lleva included, bonus, bump y upsell -- asi que
    # el chequeo habria fallado igual en los cinco embudos que llevan meses
    # vendiendo. Un chequeo que da falso positivo en todos es peor que ninguno:
    # ensenia a ignorarlo.
    if fila:
        f = fila[0]
        if not f.get("main_product_id"):
            problemas.append(f"el embudo «{CHECKOUT}» no tiene main_product_id.")
        else:
            p = supabase("GET", f"products?id=eq.{f['main_product_id']}"
                               "&select=slug,active,presale,includes,delivery_file,delivery_url")
            if not p:
                problemas.append("el main_product_id apunta a un producto que no existe.")
            else:
                p = p[0]
                if not p["active"]:
                    problemas.append(f"el producto principal «{p['slug']}» esta inactivo.")
                # Entregar es la unica parte irreversible: cobrar sin entregar es
                # un reembolso garantizado. Hay tres vias validas y basta una.
                if not (p["delivery_file"] or p["delivery_url"] or p["includes"] or p["presale"]):
                    problemas.append(
                        f"el producto principal «{p['slug']}» no tiene como entregarse: "
                        "ni archivo, ni enlace, ni productos incluidos, ni preventa.")
    return problemas


def main():
    global TOKEN, ACT_GLOBAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--validar", action="store_true",
                    help="no crea nada: le pide a Meta que valide campania y conjunto")
    ap.add_argument("--igual", action="store_true",
                    help="crear aunque las revisiones previas fallen (gasta en un embudo roto)")
    g = ap.parse_args()

    faltas = revisiones_previas()
    if faltas:
        print("\n  REVISIONES PREVIAS\n")
        for x in faltas: print(f"    !  {x}")
        if not g.igual:
            sys.exit("\n  No se creo nada. Arreglalo, o corre con --igual si sabes lo que haces.\n")
        print("\n  --igual: sigo de todas formas.\n")

    TOKEN = token_meta()
    ACT = ACT_GLOBAL = cuenta()
    print(f"\n  cuenta: {ACT}")

    ok, info = meta("GET", ACT, {"fields": "name,currency,account_status"})
    if not ok: sys.exit(f"  no puedo leer la cuenta: {info}")
    print(f"  «{info['name']}»  {info['currency']}  estado {info['account_status']} (1 = activa)")

    pid, pnombre = pagina()
    print(f"  pagina: {pnombre} ({pid})")

    print("\n  VALIDANDO (Meta revisa y no crea nada)")
    camp = spec_campania()
    camp["execution_options"] = json.dumps(["validate_only"])
    ok, d = meta("POST", f"{ACT}/campaigns", camp)
    print(f"    campania: {'OK' if ok else 'FALLA'}")
    if not ok:
        print(f"       {d}")
        sys.exit("\n  La validacion fallo. No se creo nada.\n")

    if g.validar:
        print("\n  Validacion superada: el token puede escribir en la cuenta.")
        print("  No se creo nada. Corre sin --validar para subir de verdad.\n")
        return

    print("\n  CREANDO (todo pausado)")
    cid = os.environ.get("CAMPAIGN_ID", "").strip()
    if cid:
        print(f"    campania  {cid}  (reusada)")
    else:
        ok, d = meta("POST", f"{ACT}/campaigns", spec_campania())
        if not ok: sys.exit(f"    campania: {d}")
        cid = d["id"]; print(f"    campania  {cid}")

    excluir = None
    if EXCLUIR_COMPRADORES and not os.environ.get("ADSET_ID"):
        ok, d = meta("POST", f"{ACT}/customaudiences", {
            "name": "Part 107 · ya compraron",
            "subtype": "WEBSITE",
            "retention_days": 180,
            "rule": json.dumps({"inclusions": {"operator": "or", "rules": [{
                "event_sources": [{"id": PIXEL, "type": "pixel"}],
                "retention_seconds": 180 * 86400,
                "filter": {"operator": "and", "filters": [
                    {"field": "event", "operator": "eq", "value": "Purchase"}]},
            }]}}),
        })
        if ok:
            excluir = d["id"]; print(f"    publico a excluir  {excluir}")
        else:
            print(f"    publico a excluir: no se pudo crear, sigo sin exclusion\n       {d}")

    sid = os.environ.get("ADSET_ID", "").strip()
    if sid:
        print(f"    conjunto  {sid}  (reusado)")
    prueba = spec_conjunto(cid, excluir)
    prueba["execution_options"] = json.dumps(["validate_only"])
    ok, d = (True, {}) if sid else meta("POST", f"{ACT}/adsets", prueba)
    if not sid: print(f"    conjunto (validacion): {'OK' if ok else 'FALLA'}")
    if not ok:
        print(f"       {d}")
        sys.exit(f"\n  El conjunto no valida. La campania {cid} quedo creada y PAUSADA.\n")

    if not sid:
        ok, d = meta("POST", f"{ACT}/adsets", spec_conjunto(cid, excluir))
        if not ok: sys.exit(f"    conjunto: {d}")
        sid = d["id"]; print(f"    conjunto  {sid}")

    anuncios = []
    for clave, ruta, titular, seg in VIDEOS:
        if not ruta.exists():
            print(f"    !   falta {ruta}"); continue
        print(f"    subiendo {clave} ({ruta.stat().st_size/1e6:.1f} MB)...")
        ok, d = meta("POST", f"{ACT}/advideos", {"name": f"p107-{clave}"}, archivo=ruta)
        if not ok: print(f"       {d}"); continue
        vid = d["id"]

        for _ in range(40):
            ok2, st = meta("GET", vid, {"fields": "status"})
            if ok2 and (st.get("status", {}).get("video_status") == "ready"): break
            time.sleep(6)

        ih = miniatura(ACT, ruta, seg)
        if not ih:
            print("       sin miniatura, no puedo crear el creativo"); continue

        ok, d = meta("POST", f"{ACT}/adcreatives", {
            "name": f"p107-{clave}",
            "object_story_spec": json.dumps({
                "page_id": pid,
                # `instagram_user_id`, NO `instagram_actor_id`.
                #
                # El segundo es de una API mas vieja y aca rechaza el id con
                # «must be a valid Instagram account id». Sin ninguno de los dos,
                # Meta intenta crear un perfil de Instagram respaldado por la
                # pagina y se queda colgado en «se esta creando, vuelve mas
                # tarde» -- los tres anuncios quedaron WITH_ISSUES media hora.
                # Los 25 creativos que ya funcionan en esta cuenta llevan
                # instagram_user_id.
                **({"instagram_user_id": os.environ["IG_ID"]} if os.environ.get("IG_ID") else {}),
                "video_data": {
                    "video_id": vid,
                    "image_hash": ih,
                    "title": titular,
                    "message": CUERPO[clave],
                    "link_description": DESCRIPCION,
                    "call_to_action": {"type": "LEARN_MORE",
                                       "value": {"link": DESTINO}},
                },
            }),
            # SIN MEJORAS AUTOMATICAS, UNA POR UNA.
            #
            # `standard_enhancements` quedo obsoleto (error 3858504: «La opcion
            # para incluir el campo de mejoras estandar en el anuncio esta
            # obsoleta. Define funciones individuales en su lugar»), asi que hay
            # que listarlas. No es cosmetico: estos reels llevan una banda de
            # alcance que tiene que leerse entera y sin tapar, y las figuras son
            # de la FAA reproducidas tal como las publica. Meta recortando el
            # encuadre, superponiendo texto o poniendole musica encima convierte
            # un creativo verificado en uno que no lo esta.
            "degrees_of_freedom_spec": json.dumps(
                {"creative_features_spec": {f: {"enroll_status": "OPT_OUT"} for f in (
                    # La API dice cuales acepta para este objetivo; estas cuatro
                    # son las que tocarian el creativo. Las otras tres del
                    # conjunto permitido son de catalogo y aca no hay catalogo.
                    "IG_VIDEO_NATIVE_SUBTITLE",   # ya lleva subtitulos quemados
                    "TEXT_OVERLAY_TRANSLATION",   # el texto en pantalla esta verificado en ingles
                    "IMAGE_ANIMATION",
                    "PROFILE_CARD",
                )}}),
        })
        if not ok: print(f"       creativo: {d}"); continue
        crid = d["id"]

        ok, d = meta("POST", f"{ACT}/ads", {
            "name": f"US | {clave}",
            "adset_id": sid,
            "creative": json.dumps({"creative_id": crid}),
            "status": "PAUSED",
        })
        if not ok: print(f"       anuncio: {d}"); continue
        anuncios.append((clave, d["id"]))
        print(f"       anuncio {d['id']}")

    fila = supabase("GET", f"funnels?slug=eq.{CHECKOUT}&select=id,meta_campaign_ids")
    if fila:
        ids = list(set((fila[0]["meta_campaign_ids"] or []) + [cid]))
        supabase("PATCH", f"funnels?id=eq.{fila[0]['id']}", {"meta_campaign_ids": ids})
        print(f"\n    campania vinculada al checkout «{CHECKOUT}»")

    print(f"""
  LISTO. Todo PAUSADO.

    campania  {cid}
    conjunto  {sid}   US$ {PRESUPUESTO_DIARIO}/dia, {'/'.join(PAISES)}, {EDADES[0]}-{EDADES[1]}
    anuncios  {len(anuncios)}: {', '.join(c for c, _ in anuncios)}

  Miralos y prendelos vos:
    https://adsmanager.facebook.com/adsmanager/manage/campaigns?act={ACT.replace('act_','')}
""")


if __name__ == "__main__":
    main()
