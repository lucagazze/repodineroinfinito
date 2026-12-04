#!/usr/bin/env python3
"""Revisa los cinco anuncios nuevos y que NADA de lo que corre se haya movido.

Cada linea se contesta con una medicion, no con una impresion. Donde se
compara contra «el que vende» o «el original», se compara el sha256 del texto,
no la vista de ojo.

    python3 auditoria-maths.py
"""
import hashlib, importlib.util, json, pathlib, subprocess, sys, urllib.request

RAIZ = pathlib.Path(__file__).parent
VIDEOS = RAIZ.parent / "physicstudylab-videos/out"

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta = mod.meta

FALLAS = []
def chequeo(nombre, ok, detalle=""):
    print(f"  {'OK  ' if ok else 'MAL '} {nombre:<52} {detalle}")
    if not ok:
        FALLAS.append(nombre)

def ad(i, campos="id,name,status,effective_status,adset_id,"
                 "creative{url_tags,object_story_spec}"):
    ok, d = meta("GET", i, {"fields": campos})
    if not ok:
        sys.exit(f"  no pude leer {i}: {d}")
    return d

def partes(d):
    cr = d.get("creative", {}) or {}
    vd = (cr.get("object_story_spec") or {}).get("video_data") or {}
    return cr, vd, hashlib.sha256((vd.get("message") or "").encode()).hexdigest()[:12]

# ---------------------------------------------------------------- 1. UK
print("\n1 · EL SUPLENTE BRITANICO   (05-reel4-pagina-primero)")
GANA, SUP = "120248252991190519", "120248420906270519"
g, s = ad(GANA), ad(SUP)
cg, vg, hg = partes(g); cs, vs, hs = partes(s)
chequeo("esta en el conjunto del que vende", s["adset_id"] == g["adset_id"], s["adset_id"])
chequeo("pausado", s["status"] == "PAUSED", f"{s['status']}/{s['effective_status']}")
chequeo("cuerpo IDENTICO al que vende", hs == hg, f"sha {hs} = {hg}")
chequeo("titulo identico", vs.get("title") == vg.get("title"), repr(vs.get("title")))
chequeo("pie identico", vs.get("link_description") == vg.get("link_description"))
chequeo("destino identico",
        vs["call_to_action"]["value"]["link"] == vg["call_to_action"]["value"]["link"],
        vs["call_to_action"]["value"]["link"])
chequeo("etiquetas identicas", cs.get("url_tags") == cg.get("url_tags"))
chequeo("utm_content = nombre del anuncio", "{{ad.name}}" in (cs.get("url_tags") or ""))
chequeo("nombre apto para una URL", s["name"].isascii() and " " not in s["name"], s["name"])
chequeo("EL VIDEO ES OTRO (es lo unico que cambia)",
        vs["video_id"] != vg["video_id"], f"{vs['video_id']} vs {vg['video_id']}")

# ---------------------------------------------------------------- 2. ZA
print("\n2 · LOS CUATRO DE SUDAFRICA")
ZA_CONJ = "120248376704050519"
COPIAS = [("120248421013100519", "120248376705150519"),
          ("120248421013830519", "120248376704540519"),
          ("120248421014290519", "120248376704990519")]
for nuevo, viejo in COPIAS:
    n, v = ad(nuevo), ad(viejo)
    cn, vn, hn = partes(n); cv, vv, hv = partes(v)
    chequeo(f"{n['name']:<22} cuerpo = el del original", hn == hv, f"sha {hn}")
    chequeo(f"{'':22} titulo y pie = los del original",
            vn.get("title") == vv.get("title")
            and vn.get("link_description") == vv.get("link_description"))
    chequeo(f"{'':22} mismo video, sin resubir",
            vn["video_id"] == vv["video_id"] == "1417398977085952")
    chequeo(f"{'':22} pausado y etiquetado",
            n["status"] == "PAUSED" and "{{ad.name}}" in (cn.get("url_tags") or ""))
    chequeo(f"{'':22} nombre apto para una URL",
            n["name"].isascii() and " " not in n["name"], n["name"])
tapa = ad("120248420938900519")
ct, vt, ht = partes(tapa)
chequeo("04-maths1-tapa pausado y etiquetado",
        tapa["status"] == "PAUSED" and "{{ad.name}}" in (ct.get("url_tags") or ""))
chequeo("04-maths1-tapa abre en la TAPA (otro video)",
        vt["video_id"] != "1417398977085952", vt["video_id"])
chequeo("04-maths1-tapa dice R299.99",
        "R299.99" in (vt.get("message") or ""))

# ------------------------------------------------- 3. lo que corre, intacto
print("\n3 · LO QUE CORRE HOY, SIN TOCAR")
ok, ads = meta("GET", f"{ZA_CONJ}/ads",
               {"fields": "id,name,status,creative{url_tags}", "limit": "50"})
vivos = [x for x in ads["data"] if x["status"] == "ACTIVE"]
chequeo("ZA: siguen los 3 originales activos", len(vivos) == 3,
        " · ".join(x["name"][:18] for x in vivos))
chequeo("ZA: ningun anuncio nuevo quedo encendido",
        all(x["id"] in [c[1] for c in COPIAS] for x in vivos))
chequeo("ZA: el ZZ NO USAR ya no esta",
        "120248419722540519" not in [x["id"] for x in ads["data"]])
ok, uk = meta("GET", "120248252989660519/ads",
              {"fields": "id,name,status", "limit": "50"})
ukviv = [x for x in uk["data"] if x["status"] == "ACTIVE"]
chequeo("UK: sigue 1 solo anuncio activo, el que vende",
        len(ukviv) == 1 and ukviv[0]["id"] == GANA,
        ukviv[0]["name"] if ukviv else "ninguno")
for cid, nom, esp in [("120248252407750519", "UK | CBO | Maths", "4500"),
                      ("120248376587830519", "ZA | CBO | Maths", "1500")]:
    ok, c = meta("GET", cid, {"fields": "name,status,daily_budget"})
    chequeo(f"{nom}: presupuesto y estado sin cambios",
            c["daily_budget"] == esp and c["status"] == "ACTIVE",
            f"{int(c['daily_budget'])/100:.2f} USD/dia · {c['status']}")

# ------------------------------------------- 4. identidad de Instagram
print("\n4 · IDENTIDAD DE INSTAGRAM")
for i in [SUP, "120248420938900519"] + [c[0] for c in COPIAS]:
    d = ad(i, "name,creative{object_story_spec}")
    ig = ((d["creative"]["object_story_spec"] or {}).get("instagram_user_id"))
    chequeo(f"{d['name']:<22} tiene perfil", bool(ig), ig or "FALTA — por interfaz")

# ------------------------------------------- 5. lo que dicen, contra la fuente
print("\n5 · LO QUE DICEN, CONTRA LA FUENTE")
E = {}
for l in (RAIZ / ".env.local").read_text().splitlines():
    if "=" in l and not l.startswith("#"):
        k, v = l.split("=", 1); E[k] = v.strip()
def sb(q):
    r = urllib.request.Request(f"{E['SUPABASE_URL']}/rest/v1/{q}")
    r.add_header("apikey", E["SUPABASE_SERVICE_KEY"])
    r.add_header("authorization", f"Bearer {E['SUPABASE_SERVICE_KEY']}")
    with urllib.request.urlopen(r, timeout=60) as x:
        return json.loads(x.read())
p = sb("products?slug=eq.maths-illustrated&select=id,delivery_file")[0]
precios = {x["currency"]: float(x["amount"])
           for x in sb(f"product_prices?product_id=eq.{p['id']}&select=currency,amount")}
chequeo("GBP = 13.99 en la base", precios.get("GBP") == 13.99, str(precios))
chequeo("ZAR = 299.99 en la base", precios.get("ZAR") == 299.99)
cuerpo_uk = vg.get("message") or ""
chequeo("el texto UK dice el precio de la base", "£13.99" in cuerpo_uk)
chequeo("el texto ZA dice el precio de la base",
        "R299.99" in ((vv.get("link_description") or "") + (vv.get("message") or "")))
import io
r = urllib.request.Request(
    f"{E['SUPABASE_URL']}/storage/v1/object/entregas/"
    + urllib.request.quote(p["delivery_file"]))
r.add_header("apikey", E["SUPABASE_SERVICE_KEY"])
r.add_header("authorization", f"Bearer {E['SUPABASE_SERVICE_KEY']}")
pdf = urllib.request.urlopen(r, timeout=300).read()
import fitz
doc = fitz.open(stream=pdf, filetype="pdf")
chequeo("95 paginas en el PDF que se ENTREGA", doc.page_count == 95,
        f"{doc.page_count} paginas · {len(pdf)/1e6:.2f} MB")
mapa = doc[3].get_text()
chequeo("36 conceptos en el mapa de la pagina 4",
        mapa.count("P1") + mapa.count("P2") == 36,
        f"{mapa.count('P1')} de P1 + {mapa.count('P2')} de P2")

# ------------------------------------------------- 6. los dos videos
print("\n6 · LOS DOS RENDERS (ultimo fotograma)")
FF = str(pathlib.Path.home() / ".local/bin/ffmpeg")
for arch, debe in [("maths-4.mp4", "£13.99"), ("maths-1-za.mp4", "R299.99")]:
    f = VIDEOS / arch
    chequeo(f"{arch:<16} existe", f.exists(),
            f"{f.stat().st_size/1e6:.2f} MB" if f.exists() else "")
print("     (el renglon del cierre se mira a ojo en los PNG de al lado)")
for arch in ["maths-4.mp4", "maths-1-za.mp4"]:
    subprocess.run([FF, "-v", "error", "-sseof", "-0.8", "-i", str(VIDEOS / arch),
                    "-frames:v", "1", "-y", f"/tmp/ult-{arch}.png"], check=False)

print("\n" + ("  TODO EN ORDEN.\n" if not FALLAS else
      f"  {len(FALLAS)} DESVIOS:\n" + "".join(f"    - {x}\n" for x in FALLAS)))
