#!/usr/bin/env python3
"""Sube el precio britanico de Maths Illustrated: Bruno cobra £17,00.

LO QUE DECIDIO BRUNO EL 12/11/2026: quedarse con 17 libras por venta. El IVA
britanico del 20 % lo suma la pasarela encima, asi que la tarjeta cobra
£20,40. Hoy la tarjeta cobra £16,79 y a Bruno le quedan £13,99 antes de
comision: es una suba real del 21,5 % para el comprador.

    hoy      se muestra 13,99 · se cobra 16,79 · le quedan 13,99 · neto ~12,80
    despues  se muestra 20,40 · se cobra 20,40 · le quedan 17,00 · neto ~15,56

EL PRECIO VIVE EN TRES LUGARES Y LOS TRES TIENEN QUE DECIR LO MISMO. Que
estuvieran desacoplados el 22/10 dejo la pagina prometiendo 27 mientras la
tarjeta cobraba 37, con la campania gastando.

    1. los ANUNCIOS         el cuerpo dice «£13.99»
    2. la LANDING           physicstudylab/maths/index.html, 4 lugares
    3. product_prices       GBP 13.99 -> 17.00, que es lo que se COBRA

EL ORDEN NO ES CAPRICHOSO, Y ES LA PARTE QUE IMPORTA. Entre el primer paso y
el ultimo hay minutos en que los tres no coinciden. El orden elegido hace que
en TODO momento intermedio el comprador pague MENOS de lo prometido, nunca
mas. Al reves -- subir el cobro primero -- seria crear a mano el mismo defecto
que venimos arreglando: una pagina que promete un numero y una tarjeta que
cobra otro mas alto.

POR QUE LOS ANUNCIOS SE REHACEN Y NO SE EDITAN. `url_tags` y el cuerpo viven
en el creativo, y el creativo no se edita: Meta devuelve 400. Se crea uno
nuevo con el texto corregido y se apunta el anuncio ahi. El anuncio conserva
su id, su nombre y sus etiquetas; lo que se renueva es el texto.

LO QUE NO TOCA, A PROPOSITO:
  - los bumps y los OTO de maths (toolkit 5,99, marked 11,99, solved 19,99…).
    Bruno pidio el principal.
  - ZAR y USD. Solo cambia GBP.
  - `physics-illustrated`, que tambien vale £13,99 y tiene el mismo salto de
    IVA. Es otra tienda y otra decision.

Uso:
    python3 precio-maths-uk-17.py            # ensayo: mide y no escribe
    python3 precio-maths-uk-17.py --aplicar  # los tres pasos, en orden
"""
import argparse, importlib.util, json, pathlib, re, subprocess, sys, time
import urllib.request, urllib.error

RAIZ = pathlib.Path(__file__).parent
LANDING = pathlib.Path.home() / "Documents/physicstudylab/maths/index.html"
VIEJO, NUEVO = "13.99", "20.40"      # lo que VE el comprador
COBRO_NUEVO = 17.00                  # lo que se le manda a la pasarela, sin IVA
IVA_GB = 0.20

ANUNCIOS = ["120248252991190519",    # 04-reel1-el-libro   ACTIVO, el que vende
            "120248420906270519",    # 05-reel4-pagina-primero   pausado
            "120248252990250519"]    # 01-reel3-formula-sheet    pausado

# EL PRECIO TAMBIEN ESTA ADENTRO DE UN VIDEO. De los tres, solo `maths-4`
# -- el del suplente -- cierra mostrando el precio; los otros dos cierran en
# «Link in bio · 30-day guarantee», sin numero. Asi que solo ese se vuelve a
# renderizar, y el anuncio tiene que apuntar al render nuevo: cambiar el
# cuerpo y dejar el video diciendo £13.99 seria contradecirse en pantalla.
VIDEO_NUEVO = {"120248420906270519":
               pathlib.Path.home() / "Documents/physicstudylab-videos/out/maths-4-2040.mp4"}

E = {}
for l in (RAIZ / ".env.local").read_text().splitlines():
    if "=" in l and not l.startswith("#"):
        k, v = l.split("=", 1); E[k] = v.strip()

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta, ACT, PAGINA, IG = mod.meta, mod.ACT, mod.PAGINA, mod.IG


def sb(metodo, ruta, cuerpo=None):
    req = urllib.request.Request(
        f"{E['SUPABASE_URL']}/rest/v1/{ruta}", method=metodo,
        data=json.dumps(cuerpo).encode() if cuerpo else None,
        headers={"apikey": E["SUPABASE_SERVICE_KEY"],
                 "authorization": f"Bearer {E['SUPABASE_SERVICE_KEY']}",
                 "content-type": "application/json",
                 "prefer": "return=representation"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read() or b"[]")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:400].decode()


def paga_el_checkout():
    """Lo que dice el boton del checkout vivo, para un comprador britanico."""
    u = ("https://pay.physicsstudylab.com/c/physicsstudylab/"
         "maths-illustrated?preview=1&pais=GB")
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        h = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
    except Exception as ex:
        return f"no pude leerlo: {ex}"
    m = re.search(r'class="ck-pay"[^>]*>([^<]+)<', h)
    return m.group(1).strip() if m else "no encontre el boton"


def main(ensayo):
    # ---------------------------------------------------- lo que hay hoy
    _, p = sb("GET", "products?slug=eq.maths-illustrated&select=id")
    pid = p[0]["id"]
    _, pr = sb("GET", f"product_prices?product_id=eq.{pid}&select=id,currency,amount")
    gbp = [x for x in pr if x["currency"] == "GBP"][0]
    print("\n### Maths Illustrated · Reino Unido")
    print(f"  product_prices GBP   £{gbp['amount']}  ->  £{COBRO_NUEVO:.2f}")
    print(f"  la tarjeta cobraria  £{COBRO_NUEVO * (1 + IVA_GB):.2f}  "
          f"(hoy el checkout dice «{paga_el_checkout()}»)")

    html = LANDING.read_text()
    cuantos = html.count(VIEJO)
    print(f"  landing              {cuantos} menciones de {VIEJO} en {LANDING.name}")

    for aid, f in VIDEO_NUEVO.items():
        if not f.exists():
            sys.exit(f"  NO sigo: falta el render {f}")

    textos = {}
    for aid in ANUNCIOS:
        ok, d = meta("GET", aid, {"fields": "name,status,creative{url_tags,object_story_spec}"})
        if not ok:
            sys.exit(f"  no pude leer {aid}: {d}")
        vd = (d["creative"]["object_story_spec"] or {}).get("video_data") or {}
        t = vd.get("message", "") or ""
        if f"£{VIEJO}" not in t:
            sys.exit(f"  NO sigo: {d['name']} no dice £{VIEJO}. Mirarlo a mano.")
        textos[aid] = (d, vd, t.replace(f"£{VIEJO}", f"£{NUEVO}"))
        v = VIDEO_NUEVO.get(aid)
        print(f"  anuncio {d['name']:<24} {d['status']:<8} £{VIEJO} -> £{NUEVO}"
              + (f" · video nuevo {v.name}" if v else " · el video no dice precio"))

    if cuantos != 4:
        sys.exit(f"\n  NO sigo: esperaba 4 menciones en la landing y hay {cuantos}.")

    if ensayo:
        return print("\n  [ensayo: no se escribio nada]\n")

    # ------------------------------------- 1. los anuncios (prometen menos)
    print("\n1 · LOS ANUNCIOS")
    for aid, (d, vd, nuevo_texto) in textos.items():
        vid, img = vd["video_id"], vd["image_url"]
        if aid in VIDEO_NUEVO:
            ok, vid = mod.subir_video(VIDEO_NUEVO[aid])
            if not ok:
                sys.exit(f"   ERROR subiendo {VIDEO_NUEVO[aid].name}: {vid}")
            img = mod.miniatura(vid)
            if not img:
                sys.exit("   ERROR: Meta no dio miniatura del render nuevo")
            print(f"   video nuevo {vid}")
        historia = {"page_id": PAGINA, "instagram_user_id": IG, "video_data": {
            "video_id": vid, "image_url": img,
            "title": vd["title"], "message": nuevo_texto,
            "link_description": vd.get("link_description"),
            "call_to_action": vd["call_to_action"]}}
        campos = {"name": d["name"], "url_tags": d["creative"].get("url_tags"),
                  "degrees_of_freedom_spec": json.dumps(mod.automatizaciones())}
        ok, cre = meta("POST", f"{ACT}/adcreatives",
                       {**campos, "object_story_spec": json.dumps(historia)})
        if not ok:
            del historia["instagram_user_id"]
            ok, cre = meta("POST", f"{ACT}/adcreatives",
                           {**campos, "object_story_spec": json.dumps(historia)})
        if not ok:
            sys.exit(f"   ERROR creando el creativo de {d['name']}: {cre}")
        ok, r = meta("POST", aid, {"creative": json.dumps({"creative_id": cre["id"]})})
        if not ok:
            sys.exit(f"   ERROR apuntando {d['name']} al creativo nuevo: {r}")
        print(f"   {d['name']:<24} -> creativo {cre['id']}")
        time.sleep(1)

    # ---------------------------------------------- 2. la landing (promete menos)
    print("\n2 · LA LANDING")
    LANDING.write_text(html.replace(VIEJO, NUEVO))
    print(f"   {cuantos} menciones cambiadas")
    repo = LANDING.parent.parent
    subprocess.run(["git", "add", str(LANDING)], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m",
                    "Maths UK a 20,40: el numero de la pagina ya lleva el IVA\n\n"
                    "Bruno se queda con 17,00 y la pasarela suma el 20 % encima.\n"
                    "Hasta hoy la pagina decia 13,99 y la tarjeta cobraba 16,79:\n"
                    "ahora los tres lugares -- anuncio, pagina y cobro -- dicen 20,40.\n\n"
                    "Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>"],
                   cwd=repo, check=True)
    r = subprocess.run(["git", "push"], cwd=repo, capture_output=True, text=True)
    print(f"   push: {'OK' if r.returncode == 0 else r.stderr.strip()[:200]}")
    if r.returncode != 0:
        sys.exit("   NO sigo: sin el push la pagina viva sigue diciendo 13,99.")

    # --------------------------------------------- 3. el cobro (lo ultimo)
    print("\n3 · EL COBRO")
    est, r = sb("PATCH", f"product_prices?id=eq.{gbp['id']}", {"amount": COBRO_NUEVO})
    print(f"   product_prices -> {est} {r}")
    if est >= 300:
        sys.exit("   no se escribio")

    # ------------------------------------------------------- comprobacion
    print("\n4 · COMPROBADO CONTRA LO QUE ESTA VIVO")
    _, pr2 = sb("GET", f"product_prices?id=eq.{gbp['id']}&select=amount")
    print(f"   base dice            £{pr2[0]['amount']}")
    for intento in range(6):
        time.sleep(20)
        boton = paga_el_checkout()
        print(f"   el checkout dice     «{boton}»")
        if NUEVO in boton:
            break
    print("\n   LISTO.\n" if NUEVO in boton else
          "\n   OJO: el checkout todavia no muestra el precio nuevo.\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    main(ensayo=not ap.parse_args().aplicar)
