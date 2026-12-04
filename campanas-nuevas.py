#!/usr/bin/env python3
"""Cuatro campanias nuevas -- Physics UK y Sudafrica, Finance UK y Australia.

TODO QUEDA PAUSADO. Un anuncio encendido gasta cada minuto; el interruptor lo
da Bruno. Es la regla que ya estaba escrita en subir-anuncios.py.

POR QUE SE ARMA LA CAMPANIA Y SE COPIAN SOLO LOS ANUNCIOS. `POST /copies` con
deep_copy no deja mover mas de 3 objetos a la vez y la campania de UK tiene 19
anuncios. Pero ademas no queremos los 19: de esos, QUINCE no vendieron nada. Se
copian los que si, que ya estan subidos y aprobados y conservan su historial.

  Reel 4 - LIBRO      98 compras   $1151,88
  05 Sales-Book       92 compras   $1289,49
  Reel 9 - FINAL BOOK 21 compras   $ 426,70
  15 - REEL FINAL     13 compras   $ 109,21

LO QUE SE ARREGLA DE PASO. Los conjuntos viejos arrastraban ciudades sueltas:
el de UK llevaba **Sydney** pegada a Gran Bretania, y el de Finance apuntaba a
**Singapur** con el nombre «Broad USA». Los nuevos llevan el pais y nada mas.
"""
import argparse, importlib.util, json, pathlib, sys, time
import urllib.error, urllib.parse, urllib.request

RAIZ, GRAPH = pathlib.Path(__file__).parent, "v21.0"
ACT = "act_4624146111239384"
PIXEL = "4633079520296335"

PHYSICS = ["05 Sales-Book", "Reel 4 - LIBRO", "Reel 9 - THE FINAL BOOK", "15 - REEL FINAL"]
FINANCE = None   # los tres que hay, no vendio ninguno todavia

PLAN = [
    dict(nombre="UK | CBO | Physics Study Lab | 2026-11", paises=["GB"], presupuesto=20,
         origen="UK | CBO | Physics Study Lab", otra="USA | CBO | Physics Study Lab",
         anuncios=PHYSICS, edad=(18, 65)),
    dict(nombre="ZA | CBO | Physics Study Lab | 2026-11", paises=["ZA"], presupuesto=20,
         origen="UK | CBO | Physics Study Lab", otra="USA | CBO | Physics Study Lab",
         anuncios=PHYSICS, edad=(18, 65)),
    dict(nombre="UK | CBO | Finance Study Lab | 2026-11", paises=["GB"], presupuesto=20,
         origen="CBO | Finance Study Lab | Kit", otra=None, anuncios=FINANCE, edad=(21, 65)),
    dict(nombre="AU | CBO | Finance Study Lab | 2026-11", paises=["AU"], presupuesto=20,
         origen="CBO | Finance Study Lab | Kit", otra=None, anuncios=FINANCE, edad=(21, 65)),
]

spec = importlib.util.spec_from_file_location("p", RAIZ / "crear-pixel-107.py")
mod = importlib.util.module_from_spec(spec)
_argv = sys.argv[:]; sys.argv = ["x", "--ver"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _argv
TOKEN = mod.descifrar(mod.supabase(
    "GET", "app_settings?key=eq.meta_connection&select=value")[0]["value"]["token_enc"])


def meta(metodo, ruta, params=None):
    p = dict(params or {}); p["access_token"] = TOKEN
    url = f"https://graph.facebook.com/{GRAPH}/{ruta}"
    req = (urllib.request.Request(url + "?" + urllib.parse.urlencode(p)) if metodo == "GET"
           else urllib.request.Request(url, data=urllib.parse.urlencode(p).encode(), method="POST"))
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return True, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        crudo = e.read().decode(errors="replace")
        try:
            err = json.loads(crudo).get("error", {})
            return False, f"HTTP {e.code} — {err.get('message','')} {err.get('error_user_msg','')}"[:300]
        except Exception:
            return False, f"HTTP {e.code} — {crudo[:260]}"


def clonar(src, adset_id, nombre):
    """Rehace el anuncio en el conjunto nuevo en vez de copiarlo.

    POR QUE NO `POST /copies`. Los cuatro creativos que venden traen clavado
    `instagram_user_id: 17841437509345305` en su object_story_spec, y la cuenta
    publicitaria NO tiene permiso sobre esa cuenta de Instagram: la pagina
    «Physics Study Lab» (1286877647842413) pertenece al portfolio
    `algoritmia_desarrollos`, que no es ninguno de los dos de Bruno. Copiar
    revalida ese permiso y rebota, y asi quedaron las campanias vacias.

    MEDIDO el 2026-11-05: el mismo creativo, con el mismo page_id y sin el campo
    `instagram_user_id`, lo acepta la misma cuenta. Meta deriva entonces la
    identidad de la pagina. Asi que se reconstruye el creativo sin ese campo.

    `image_url` e `image_hash` no pueden ir juntos en video_data -- Meta
    contesta «ObjectStorySpecRedundant». Se manda el hash, que es estable; la
    url que devuelve la lectura es firmada y caduca.
    """
    ok, a = meta("GET", src, {"fields": "name,creative{object_story_spec,url_tags},tracking_specs"})
    if not ok: return False, f"no pude leer el anuncio origen: {a}"
    oss = (a.get("creative") or {}).get("object_story_spec")
    if not oss: return False, "el anuncio origen no tiene object_story_spec"

    oss.pop("instagram_user_id", None); oss.pop("instagram_actor_id", None)
    for k in ("video_data", "link_data"):
        if k in oss and oss[k].get("image_hash"):
            oss[k].pop("image_url", None)

    campos = {"name": f"{nombre} | creativo", "object_story_spec": json.dumps(oss)}
    etiquetas = (a.get("creative") or {}).get("url_tags")
    if etiquetas: campos["url_tags"] = etiquetas
    ok, c = meta("POST", f"{ACT}/adcreatives", campos)
    if not ok: return False, f"creativo: {c}"

    ok, r = meta("POST", f"{ACT}/ads", {
        "name": nombre, "adset_id": adset_id, "status": "PAUSED",
        "creative": json.dumps({"creative_id": c["id"]}),
    })
    return (True, r["id"]) if ok else (False, f"anuncio: {r}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ver", action="store_true")
    g = ap.parse_args()

    ok, d = meta("GET", f"{ACT}/campaigns", {"fields": "id,name", "limit": 100})
    if not ok: sys.exit(f"no puedo listar: {d}")
    campanias = {c["name"]: c["id"] for c in d["data"]}

    # Los anuncios disponibles, por nombre, de las campanias que ya corrieron.
    # Si Meta contesta «User request limit reached» a la mitad, el diccionario
    # queda incompleto y el script diria «NO ENCUENTRO» de anuncios que existen.
    # Mejor abortar: copiar la mitad de los creativos es peor que no copiar.
    disponibles, fallos = {}, []
    for nom, cid in campanias.items():
        ok, d = meta("GET", f"{cid}/ads", {"fields": "id,name", "limit": 60})
        if not ok:
            fallos.append(f"{nom}: {d}"); continue
        for a in d.get("data", []):
            disponibles.setdefault(a["name"], a["id"])
    if fallos:
        print("\n  NO PUDE LEER LOS ANUNCIOS DE:")
        for f in fallos: print("   -", f)
        sys.exit("\n  Abortado: con la lista incompleta no se sabe que falta de verdad.\n")

    for P in PLAN:
        print(f"\n=== {P['nombre']}")
        # Si la campania ya existe pero quedo SIN anuncios -- que es como quedan
        # cuando la cuenta publicitaria perdio el acceso a la cuenta de
        # Instagram -- se reusa y se le copian los anuncios. Volver a crearla
        # dejaria dos campanias con el mismo nombre y el mismo presupuesto.
        reusar = None
        if P["nombre"] in campanias:
            cid0 = campanias[P["nombre"]]
            ok0, d0 = meta("GET", f"{cid0}/ads", {"fields": "id", "limit": 5})
            if ok0 and d0.get("data"):
                print(f"    ya existe con {len(d0['data'])} anuncios ({cid0})"); continue
            ok0, d0 = meta("GET", f"{cid0}/adsets", {"fields": "id", "limit": 5})
            reusar = (cid0, d0["data"][0]["id"]) if ok0 and d0.get("data") else None
            print(f"    existe y esta VACIA ({cid0}): le copio los anuncios")
        quiere = P["anuncios"]
        if quiere is None:   # todos los de la campania origen
            ok, d = meta("GET", f"{campanias[P['origen']]}/ads", {"fields": "id,name", "limit": 60})
            if not ok:
                print(f"    no pude leer los anuncios de «{P['origen']}»: {d}"); continue
            quiere = [a["name"] for a in d.get("data", [])]
        faltan = [n for n in quiere if n not in disponibles]
        print(f"    {len(quiere)} anuncios a copiar" + (f" · NO ENCUENTRO: {faltan}" if faltan else ""))
        if g.ver: continue

        if reusar:
            cid, aid = reusar
        else:
          ok, c = meta("POST", f"{ACT}/campaigns", {
            "name": P["nombre"], "objective": "OUTCOME_SALES", "status": "PAUSED",
            "special_ad_categories": "[]", "bid_strategy": "LOWEST_COST_WITHOUT_CAP",
            "daily_budget": str(P["presupuesto"] * 100),
          })
          if not ok: print(f"    FALLO la campania: {c}"); continue
          cid = c["id"]; print(f"    campania {cid}")

          targeting = {
              "geo_locations": {"countries": P["paises"], "location_types": ["home", "recent"]},
              "age_min": P["edad"][0], "age_max": P["edad"][1], "locales": [6, 24],
              "targeting_automation": {"advantage_audience": 1},
          }
          ok, a = meta("POST", f"{ACT}/adsets", {
              "name": f"{P['paises'][0]} | Broad", "campaign_id": cid, "status": "PAUSED",
              "optimization_goal": "OFFSITE_CONVERSIONS", "billing_event": "IMPRESSIONS",
              "promoted_object": json.dumps({"pixel_id": PIXEL, "custom_event_type": "PURCHASE"}),
              "attribution_spec": json.dumps([{"event_type": "CLICK_THROUGH", "window_days": 7},
                                              {"event_type": "VIEW_THROUGH", "window_days": 1}]),
              "targeting": json.dumps(targeting),
          })
          if not ok: print(f"    FALLO el conjunto: {a}"); continue
          aid = a["id"]; print(f"    conjunto {aid} · {P['paises']} · {P['edad'][0]}-{P['edad'][1]}")

        for nombre in quiere:
            if nombre not in disponibles: continue
            ok, r = clonar(disponibles[nombre], aid, nombre)
            print(f"      {'OK ' if ok else 'FALLO'} {nombre[:38]}" + (f" — anuncio {r}" if ok else f" — {r}"))
            time.sleep(2)


if __name__ == "__main__":
    main()
