#!/usr/bin/env python3
"""Clona una campania que YA corrio y le cambia el pais. Todo queda PAUSADO.

POR QUE CLONAR Y NO ARMAR DE CERO. Los creativos que vendieron ya estan subidos
y aprobados: «Reel 4 - LIBRO» hizo 98 compras y «05 Sales-Book» 92. Volver a
subir los videos los manda otra vez a revision y pierde el historial del
anuncio. `POST /{id}/copies` con deep_copy trae campania, conjunto y anuncios.

LO QUE SE LIMPIA AL CLONAR, y hay que limpiarlo:
  - Los conjuntos viejos arrastran ciudades sueltas. El de UK y el de Finance
    llevaban **Sydney** pegada al pais, y el de Finance apuntaba a **Singapur**
    con el nombre «Broad USA». Un pais mal puesto gasta igual.
  - El presupuesto: el clon hereda el de la campania vieja.

PAUSADO SIEMPRE. Un anuncio encendido gasta cada minuto y las decisiones que lo
encienden cuestan plata antes de que nadie mire. El interruptor lo da Bruno.

  python3 clonar-campana.py --ver       -> que haria, sin tocar nada
  python3 clonar-campana.py             -> clona, pausado
"""
import argparse, importlib.util, json, pathlib, sys, time
import urllib.error, urllib.parse, urllib.request

RAIZ = pathlib.Path(__file__).parent
GRAPH = "v21.0"
ACT = "act_4624146111239384"

# (nombre nuevo, campania origen, paises, presupuesto diario USD)
PLAN = [
    ("UK | CBO | Physics Study Lab | 2026-11", "UK | CBO | Physics Study Lab", ["GB"], 20),
    ("ZA | CBO | Physics Study Lab | 2026-11", "UK | CBO | Physics Study Lab", ["ZA"], 20),
    ("UK | CBO | Finance Study Lab | 2026-11", "CBO | Finance Study Lab | Kit", ["GB"], 20),
    ("AU | CBO | Finance Study Lab | 2026-11", "CBO | Finance Study Lab | Kit", ["AU"], 20),
]

# OJO: crear-pixel-107.py parsea sys.argv al importarse, asi que hay que
# prestarselo y DEVOLVERLO. Sin devolverlo, el argparse de abajo lee «--ver» y
# este script no hace nunca nada -- y lo dice todo como si lo hubiera hecho.
spec = importlib.util.spec_from_file_location("p", RAIZ / "crear-pixel-107.py")
mod = importlib.util.module_from_spec(spec)
_argv = sys.argv[:]
sys.argv = ["x", "--ver"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _argv
TOKEN = mod.descifrar(mod.supabase(
    "GET", "app_settings?key=eq.meta_connection&select=value")[0]["value"]["token_enc"])


def meta(metodo, ruta, params=None):
    params = dict(params or {}); params["access_token"] = TOKEN
    url = f"https://graph.facebook.com/{GRAPH}/{ruta}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return True, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        crudo = e.read().decode(errors="replace")
        try:
            err = json.loads(crudo).get("error", {})
            return False, f"HTTP {e.code} — {err.get('message','')} {err.get('error_user_msg','')}"
        except Exception:
            return False, f"HTTP {e.code} — {crudo[:300]}"


def campanias():
    ok, d = meta("GET", f"{ACT}/campaigns", {"fields": "id,name,status", "limit": 100})
    if not ok: sys.exit(f"  no pude listar campanias: {d}")
    return d.get("data", [])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ver", action="store_true")
    g = ap.parse_args()
    existentes = {c["name"]: c for c in campanias()}

    for nuevo, origen, paises, presupuesto in PLAN:
        print(f"\n=== {nuevo}")
        if nuevo in existentes:
            print(f"    ya existe ({existentes[nuevo]['id']}), no clono otra vez"); continue
        src = existentes.get(origen)
        if not src:
            print(f"    NO ENCUENTRO la campania origen «{origen}»"); continue
        print(f"    clona de «{origen}» ({src['id']}) · paises {paises} · ${presupuesto}/dia · PAUSADA")
        if g.ver: continue

        ok, d = meta("POST", f"{src['id']}/copies", {
            "deep_copy": "true", "status_option": "PAUSED",
            "rename_options": json.dumps({"rename_strategy": "NO_RENAME"}),
        })
        if not ok: print(f"    FALLO la copia: {d}"); continue
        cid = d.get("copied_campaign_id") or d.get("id")
        print(f"    copiada: {cid}")
        time.sleep(4)

        ok, _ = meta("POST", cid, {"name": nuevo, "daily_budget": str(presupuesto * 100),
                                   "status": "PAUSED"})
        print(f"    nombre y presupuesto: {'OK' if ok else _}")

        ok, d = meta("GET", f"{cid}/adsets", {"fields": "id,name,targeting,status", "limit": 20})
        for a in (d.get("data", []) if ok else []):
            t = a.get("targeting") or {}
            # El pais, limpio: nada de ciudades heredadas ni de un pais que no es.
            t["geo_locations"] = {"countries": paises, "location_types": ["home", "recent"]}
            ok2, r2 = meta("POST", a["id"], {
                "targeting": json.dumps(t), "status": "PAUSED",
                "name": f"{paises[0]} | Broad",
            })
            print(f"    conjunto {a['id']}: {'geo y pausa OK' if ok2 else r2}")
        print(f"    anuncios: quedan como vinieron, pausados con la campania")


if __name__ == "__main__":
    main()
