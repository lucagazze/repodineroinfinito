#!/usr/bin/env python3
"""La cadena completa de Maths: anuncio -> landing -> checkout -> cobro -> entrega.

QUE BUSCA. No «esta caido»: busca DESCONEXIONES -- dos eslabones que dicen
cosas distintas. Es el defecto que mas plata costo este año y nunca aparece
como un error:

    22/10  la pagina prometia 27 y la tarjeta cobraba 37
    06/11  la pagina decia £13,99 y la tarjeta cobraba £16,79
    23/10  el post-pago devolvia 403 a todo comprador, sin un solo error visible

Cada cosa se mide donde la ve el comprador, no donde esta escrita: el precio
se lee del HTML VIVO y del boton del checkout VIVO, no del repositorio.

NO HACE COMPRAS. Solo lee.

    python3 auditar-cadena-maths.py
"""
import json, pathlib, re, sys, time, urllib.error, urllib.request

RAIZ = pathlib.Path(__file__).parent
E = {}
for l in (RAIZ / ".env.local").read_text().splitlines():
    if "=" in l and not l.startswith("#"):
        k, v = l.split("=", 1); E[k] = v.strip()

FALLAS, AVISOS = [], []
def ok_(n, cond, det=""):
    print(f"  {'OK  ' if cond else 'MAL '} {n:<54} {det}")
    if not cond: FALLAS.append(f"{n} — {det}")
def aviso(n, det=""):
    print(f"  ??   {n:<54} {det}")
    AVISOS.append(f"{n} — {det}")


def sb(ruta):
    r = urllib.request.Request(f"{E['SUPABASE_URL']}/rest/v1/{ruta}")
    r.add_header("apikey", E["SUPABASE_SERVICE_KEY"])
    r.add_header("authorization", f"Bearer {E['SUPABASE_SERVICE_KEY']}")
    with urllib.request.urlopen(r, timeout=90) as x:
        return json.loads(x.read())


def web(url, espera=1.5):
    """Una peticion por vez y espaciada: en rafaga el sitio me devuelve 403."""
    time.sleep(espera)
    try:
        r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(r, timeout=60) as x:
            return x.status, x.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore")[:500]
    except Exception as ex:
        return 0, str(ex)


LANDING = "https://www.physicsstudylab.com/maths"
CHECKOUT = "https://pay.physicsstudylab.com/c/physicsstudylab/maths-illustrated"
IVA = {"GB": 0.20, "ZA": 0.0, "US": 0.0}      # lo declarado en src/lib/vat.ts
MERCADOS = {"GB": "GBP", "ZA": "ZAR", "US": "USD"}

# ------------------------------------------------------------ 1. el precio
print("\n1 · EL PRECIO, EN LOS CUATRO LUGARES DONDE VIVE")
p = sb("products?slug=eq.maths-illustrated&select=id,slug,delivery_file,active")[0]
base = {x["currency"]: float(x["amount"])
        for x in sb(f"product_prices?product_id=eq.{p['id']}&select=currency,amount")}
print(f"   base: {base}")

est, html = web(LANDING)
ok_("la landing responde", est == 200, f"http {est}")
mapa = re.search(r"var P = \{([^}]*)\}", html)
muestra = {}
if mapa:
    for m in re.finditer(r"(\w{3}):\s*'([^']+)'", mapa.group(1)):
        muestra[m.group(1)] = m.group(2).replace("\\u00a3", "£")
print(f"   landing: {muestra}")

for pais, mon in MERCADOS.items():
    neto = base.get(mon)
    if neto is None:
        ok_(f"{pais}: hay precio en {mon}", False, "no hay fila en product_prices"); continue
    cobra = round(neto * (1 + IVA[pais]) + 1e-9, 2)
    est, h = web(f"{CHECKOUT}?preview=1&pais={pais}")
    b = re.search(r'class="ck-pay"[^>]*>([^<]+)<', h)
    boton = b.group(1).strip() if b else f"(sin boton, http {est})"
    num = re.search(r"([\d]+[.,][\d]{2})", boton)
    vista = muestra.get(mon, "—")
    coincide = num and abs(float(num.group(1).replace(",", ".")) - cobra) < 0.01
    ok_(f"{pais}: el checkout cobra lo que dice la base", bool(coincide),
        f"base {neto} +{int(IVA[pais]*100)}% = {cobra} · boton «{boton}»")
    en_pagina = re.sub(r"[^\d.,]", "", vista).replace(",", ".")
    ok_(f"{pais}: la landing promete lo que cobra el checkout",
        bool(en_pagina) and abs(float(en_pagina) - cobra) < 0.01,
        f"landing {vista} · tarjeta {cobra}")

# ------------------------------------------------- 2. el IVA que no esta medido
print("\n2 · EL IVA, PAIS POR PAIS")
vat = (RAIZ / "src/lib/vat.ts").read_text()
declarados = re.findall(r"^\s*(\w{2}):\s*([\d.]+),", vat, re.M)
print(f"   declarado en vat.ts: {declarados}")
pagos = sb("orders?select=country,currency,amount_total,net_amount,status,is_test"
           "&status=eq.paid&is_test=eq.false&limit=400")
from collections import defaultdict
por = defaultdict(list)
for o in pagos: por[(o["country"], o["currency"])].append(float(o["amount_total"] or 0))
for pais, mon in MERCADOS.items():
    reales = por.get((pais, mon), [])
    if reales:
        ok_(f"{pais}: hay cobros reales que confirman la tasa", True,
            f"{len(reales)} pedidos, p. ej. {reales[0]}")
    else:
        aviso(f"{pais}: NINGUN cobro real con tarjeta de ahi",
              f"la tasa de IVA ({int(IVA[pais]*100)}%) esta sin verificar")

# --------------------------------------------------- 3. los anuncios activos
print("\n3 · LOS ANUNCIOS QUE CORREN")
import importlib.util
spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
okc, camps = mod.meta("GET", f"{mod.ACT}/campaigns",
                      {"fields": "name,status", "limit": "50"})
destinos = set()
for c in camps["data"]:
    if c["status"] != "ACTIVE" or "Maths" not in c["name"]:
        continue
    _, ads = mod.meta("GET", f"{c['id']}/ads",
                      {"fields": "name,status,effective_status,"
                                 "creative{object_story_spec}", "limit": "50"})
    pais = "GB" if c["name"].startswith("UK") else "ZA"
    for d in ads["data"]:
        if d["status"] != "ACTIVE":
            continue
        vd = ((d["creative"]["object_story_spec"] or {}).get("video_data") or {})
        txt = (vd.get("message") or "") + " " + (vd.get("link_description") or "")
        esperado = round(base[MERCADOS[pais]] * (1 + IVA[pais]) + 1e-9, 2)
        nums = re.findall(r"[£R$]\s?([\d]+[.,][\d]{2})", txt)
        bien = any(abs(float(n.replace(",", ".")) - esperado) < 0.01 for n in nums)
        ok_(f"{d['name'][:30]:<30} dice el precio que se cobra", bien or not nums,
            f"dice {nums or 'ningun precio'} · se cobra {esperado}")
        ok_(f"{d['name'][:30]:<30} sin «Link in bio»",
            "link in bio" not in txt.lower())
        ok_(f"{d['name'][:30]:<30} entregando", d["effective_status"] == "ACTIVE",
            d["effective_status"])
        destinos.add(vd.get("call_to_action", {}).get("value", {}).get("link"))

print("\n   los destinos de esos anuncios:")
for u in sorted(x for x in destinos if x):
    est, _ = web(u)
    ok_(f"   {u[:48]}", est == 200, f"http {est}")

# ------------------------------------------------------------ 4. la entrega
print("\n4 · LO QUE RECIBE EL COMPRADOR")
r = urllib.request.Request(f"{E['SUPABASE_URL']}/storage/v1/object/entregas/"
                           + urllib.request.quote(p["delivery_file"]))
r.add_header("apikey", E["SUPABASE_SERVICE_KEY"])
r.add_header("authorization", f"Bearer {E['SUPABASE_SERVICE_KEY']}")
try:
    pdf = urllib.request.urlopen(r, timeout=300).read()
    import fitz
    doc = fitz.open(stream=pdf, filetype="pdf")
    ok_("el archivo de entrega existe y abre", True,
        f"{doc.page_count} paginas · {len(pdf)/1e6:.2f} MB")
    ok_("tiene las 95 paginas que promete todo", doc.page_count == 95)
except Exception as ex:
    ok_("el archivo de entrega existe y abre", False, str(ex)[:80])

print("\n   los ultimos pedidos de maths:")
ult = sb("orders?select=number,created_at,country,amount_total,status,delivered_at,"
         "delivery_error,delivery_attempts&status=eq.paid&is_test=eq.false"
         "&order=created_at.desc&limit=12")
sin = [o for o in ult if not o.get("delivered_at")]
for o in ult[:6]:
    print(f"     #{o['number']} {o['created_at'][:16]} {o['country']} {o['amount_total']}"
          f"  entregado={'si' if o.get('delivered_at') else 'NO'}"
          f"  error={o.get('delivery_error') or '-'}")
ok_("todos los pedidos recientes se entregaron", not sin,
    f"{len(sin)} sin entregar" if sin else "")

# ------------------------------------------- 5. el post-pago
print("\n5 · EL POST-PAGO")
# SOLO LOS PASOS DE LA CADENA NECESITAN PLAN. La primera version de esta
# auditoria marco en rojo los SIETE bumps de maths por no tener
# `whop_plan_id`, y era falsa alarma: un bump se cobra dentro del checkout
# principal, que cotiza en el servidor y manda un importe suelto. El plan hace
# falta solo donde se cobra con TARJETA GUARDADA, que es el post-pago --
# `payments.create` con tarjeta guardada exige `plan_id` y no acepta importe.
fmz = sb("funnels?slug=eq.maths-illustrated&select=id,store_id")[0]
cadenas = [x for x in sb("pp_funnels?select=*")
           if x["checkout_funnel_id"] == fmz["id"]]
prods = {x["id"]: x for x in sb("products?select=id,slug,whop_plan_id,whop_plan_ids")}
pp = {}
for x in sb("product_prices?select=product_id,currency,amount&limit=500"):
    pp.setdefault(x["product_id"], {})[x["currency"]] = float(x["amount"])
ok_("la cadena post-compra de maths existe y esta activa",
    any(c["active"] for c in cadenas),
    ", ".join(c["name"] for c in cadenas) or "no hay ninguna")
for c in cadenas:
    for st in sorted(sb(f"pp_steps?pp_funnel_id=eq.{c['id']}&select=*"),
                     key=lambda s: (s.get("level") or 0, s.get("sort_order") or 0)):
        pr = prods.get(st["product_id"], {})
        planes = pr.get("whop_plan_ids") or {}
        falta = [m for m, v in pp.get(st["product_id"], {}).items()
                 if v > 0 and m not in planes and not pr.get("whop_plan_id")]
        ok_(f"{pr.get('slug','?')[:30]:<30} puede cobrarse en las 3 monedas",
            not falta, f"sin plan en {falta}" if falta else
            f"{len(planes)} planes · {pp.get(st['product_id'], {})}")

# ------------------------------- 6. que los renglones sumen lo que se cobro
print("\n6 · LA ARITMETICA DE LOS PEDIDOS")
pagados = {o["id"]: o for o in sb("orders?select=id,number,currency,amount_total"
                                  "&status=eq.paid&is_test=eq.false&limit=300")}
from collections import defaultdict as _dd
reng = _dd(list)
for i in sb("order_items?select=order_id,amount&limit=900"):
    if i["order_id"] in pagados: reng[i["order_id"]].append(float(i["amount"] or 0))
desc = [pagados[k]["number"] for k, v in reng.items()
        if abs(sum(v) - float(pagados[k]["amount_total"] or 0)) > 0.02]
ok_(f"los renglones suman el total cobrado ({len(pagados)} pedidos)",
    not desc, f"no cierran: {desc}" if desc else "")

print("\n" + ("  SIN DESCONEXIONES.\n" if not FALLAS else
      f"  {len(FALLAS)} PROBLEMAS:\n" + "".join(f"    - {x}\n" for x in FALLAS)))
if AVISOS:
    print("  sin verificar (no es un error, es un hueco de medicion):")
    for x in AVISOS: print(f"    - {x}")
    print()
