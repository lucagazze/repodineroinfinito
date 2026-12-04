#!/usr/bin/env python3
"""Le pone las etiquetas UTM al anuncio nuevo de Sudafrica. SOLO a ese.

EL DEFECTO, ENCONTRADO EL 12/11/2026. Los anuncios britanicos llevan
`url_tags` con `utm_content={{ad.name}}`, y por eso las 15 ventas de Maths se
pueden atribuir al anuncio exacto. Los de Sudafrica NO llevan ninguna: los
tres que corren tienen `url_tags: None`, y el que cree hoy tambien.

Hasta hoy no se noto porque Sudafrica vendio cero: no habia nada que atribuir
mal. Pero si el creativo nuevo vende, la venta llega sin `utm_content` y no se
va a poder decir cual de los cuatro anuncios la hizo -- que es exactamente la
pregunta que el anuncio existe para contestar.

SOLO TOCA EL MIO, QUE ESTA PAUSADO. Los tres que corren (…705150519,
…704540519, …704990519) se quedan como estan: son anuncios ACTIVOS y eso lo
decide Bruno. Si se les pone, la etiqueta arranca desde cero igual, asi que no
hay nada que recuperar de los 39,34 USD ya gastados.

Uso:
    python3 utm-anuncio-za.py           # ensayo
    python3 utm-anuncio-za.py --poner
"""
import argparse, importlib.util, sys, pathlib

RAIZ = pathlib.Path(__file__).parent
ANUNCIO = "120248419722540519"        # «4 · 36 concepts, each one drawn», PAUSADO
TAGS = ("utm_source=meta&utm_medium=paid&utm_campaign=maths_za_nov26"
        "&utm_content={{ad.name}}&utm_term={{placement}}")

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta = mod.meta

ap = argparse.ArgumentParser(); ap.add_argument("--poner", action="store_true")
poner = ap.parse_args().poner

ok, a = meta("GET", ANUNCIO, {"fields": "name,status,creative{id,url_tags}"})
if not ok:
    sys.exit(f"  no pude leerlo: {a}")
if a["status"] != "PAUSED":
    sys.exit(f"  NO lo toco: {a['name']} esta {a['status']}, no PAUSED")
print(f"\n  {a['name']}  ({a['status']})")
print(f"  creativo {a['creative']['id']}  url_tags ahora: {a['creative'].get('url_tags')!r}")
print(f"  url_tags a poner: {TAGS}")
if not poner:
    sys.exit("\n  [ensayo: no se escribio nada]\n")

ok, r = meta("POST", a["creative"]["id"], {"url_tags": TAGS})
print(f"  respuesta: {r}")
ok, b = meta("GET", ANUNCIO, {"fields": "creative{url_tags}"})
ahora = b["creative"].get("url_tags")
print(f"  releido:   {ahora!r}")
print("\n  LISTO.\n" if ahora == TAGS else
      "\n  NO quedo. El creativo no admite editarse: hay que rehacer el anuncio.\n")
