#!/usr/bin/env python3
"""Crea el pixel propio de Biology Study Lab, lo registra y lo cuelga del embudo.

UN PIXEL DE META NO SE PUEDE BORRAR. Por eso este fichero mira primero: lista
los que ya existen en la cuenta y, si encuentra uno con el mismo nombre, lo
reusa en vez de crear otro. Crear un pixel duplicado es un error permanente.

Lo que hace, en orden:
  1. lista los pixeles de la cuenta publicitaria
  2. crea «Biology Study Lab» si no esta
  3. lo registra en `pixels` de la tienda physicsstudylab
  4. lo pone en funnels.pixel_ids del embudo biology-illustrated

Lo que NO hace, y hay que hacer a mano: el token de la API de Conversiones. Se
genera en Events Manager y se carga con conectar-pixel.py, que lo pide a ciegas
y lo guarda cifrado. Sin ese token el pixel del navegador funciona igual; lo que
falta es la compra reportada desde el servidor.

  python3 crear-pixel-biologia.py --ver    -> solo lista, no crea ni toca nada
  python3 crear-pixel-biologia.py          -> crea y registra
"""
import argparse, base64, json, os, pathlib, subprocess, sys
import urllib.error, urllib.parse, urllib.request

RAIZ = pathlib.Path(__file__).parent
GRAPH = "v21.0"
TIENDA = "physicsstudylab"
CHECKOUT = "biology-illustrated"
NOMBRE = "Biology Study Lab"
NEGOCIO = "415991975921635"        # el portfolio «Bruno Gazze»


def entorno():
    env = {}
    for l in (RAIZ / ".env.local").read_text().splitlines():
        if "=" in l and not l.startswith("#"):
            k, v = l.split("=", 1); env[k] = v.strip()
    return env

E = entorno()


def supabase(metodo, ruta, cuerpo=None):
    req = urllib.request.Request(
        f"{E['SUPABASE_URL']}/rest/v1/{ruta}", method=metodo,
        data=json.dumps(cuerpo).encode() if cuerpo else None,
        headers={"apikey": E["SUPABASE_SERVICE_KEY"],
                 "authorization": f"Bearer {E['SUPABASE_SERVICE_KEY']}",
                 "content-type": "application/json",
                 "prefer": "return=representation"})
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



TOKEN = None


def meta(metodo, ruta, params=None):
    params = dict(params or {}); params["access_token"] = TOKEN
    url = f"https://graph.facebook.com/{GRAPH}/{ruta}"
    if metodo == "GET":
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode(),
                                     method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return True, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        crudo = e.read().decode(errors="replace")
        try:
            err = json.loads(crudo).get("error", {})
            return False, f"HTTP {e.code} — {err.get('message','')} {err.get('error_user_msg','')}"
        except Exception:
            return False, f"HTTP {e.code} — {crudo[:400]}"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def main():
    global TOKEN
    ap = argparse.ArgumentParser()
    ap.add_argument("--ver", action="store_true", help="solo listar, no crear nada")
    g = ap.parse_args()

    fila = supabase("GET", "app_settings?key=eq.meta_connection&select=value")
    enc = (fila[0]["value"] if fila else {}).get("token_enc")
    if not enc:
        sys.exit("\n  No hay token de Meta. Corre conectar-ads.py primero.\n")
    TOKEN = descifrar(enc)

    tienda = supabase("GET", f"stores?slug=eq.{TIENDA}&select=id,meta_ad_account_id")[0]
    ACT = "act_" + str(tienda["meta_ad_account_id"]).replace("act_", "")
    print(f"\n  cuenta: {ACT}")

    ok, d = meta("GET", f"{ACT}/adspixels", {"fields": "id,name", "limit": 50})
    if not ok:
        sys.exit(f"  no puedo listar los pixeles: {d}")
    existentes = d.get("data", [])
    print(f"  pixeles en la cuenta: {len(existentes)}")
    for p in existentes:
        print(f"    {p['id']}  {p.get('name','(sin nombre)')}")

    # Y los del negocio: uno puede existir sin estar compartido con la cuenta, y
    # entonces no sale arriba. Buscar solo en la cuenta crearia un duplicado
    # permanente.
    ok2, d2 = meta("GET", f"{NEGOCIO}/adspixels", {"fields": "id,name", "limit": 50})
    delNegocio = d2.get("data", []) if ok2 else []
    if ok2:
        nuevos = [p for p in delNegocio if p["id"] not in {x["id"] for x in existentes}]
        print(f"  pixeles del negocio no compartidos con la cuenta: {len(nuevos)}")
        for p in nuevos:
            print(f"    {p['id']}  {p.get('name','(sin nombre)')}")
    else:
        print(f"  (no pude listar los del negocio: {d2})")

    todos = existentes + [p for p in delNegocio
                          if p["id"] not in {x["id"] for x in existentes}]
    ya = next((p for p in todos if p.get("name", "").strip().lower() == NOMBRE.lower()), None)

    if g.ver:
        print(f"\n  «{NOMBRE}»: {'YA EXISTE, id ' + ya['id'] if ya else 'no existe'}")
        print("  --ver: no se creo ni se toco nada.\n")
        return

    if ya:
        pid = ya["id"]
        print(f"\n  «{NOMBRE}» ya existia: {pid}. No creo otro.")
    else:
        # EL PIXEL SE CREA EN EL NEGOCIO, NO EN LA CUENTA.
        #
        # Medido: POST act_.../adspixels devuelve «(#6200) A pixel already
        # exists for this account». Una cuenta publicitaria posee UN pixel y
        # nada mas; los dos que ya hay (Maths y Physics) no son suyos, son del
        # portfolio y estan COMPARTIDOS con ella. Asi que el pixel nuevo nace
        # en el negocio y despues se comparte, que es como nacieron los otros.
        ok, d = meta("POST", f"{NEGOCIO}/adspixels", {"name": NOMBRE})
        if not ok:
            sys.exit(f"""
  no pude crear el pixel en el negocio: {d}

  Si dice que falta `business_management`, el token no puede crear pixeles y
  hay que hacerlo a mano una sola vez:
    business.facebook.com > Configuracion del negocio > Origenes de datos >
    Conjuntos de datos > Agregar > nombre «{NOMBRE}» > asignarlo a {ACT}
  Despues volve a correr este script: lo va a encontrar y seguir solo.
""")
        pid = d["id"]
        print(f"\n  pixel creado en el negocio: {pid}  «{NOMBRE}»")

        ok, d = meta("POST", f"{pid}/shared_accounts",
                     {"account_id": ACT.replace("act_", ""), "business": NEGOCIO})
        print(f"  compartido con {ACT}: {'OK' if ok else d}")

    # --- registrarlo en la base ------------------------------------------------
    fila = supabase("GET", f"pixels?store_id=eq.{tienda['id']}&pixel_id=eq.{pid}&select=id")
    if fila:
        fid = fila[0]["id"]; print(f"  ya estaba registrado en la base: {fid}")
    else:
        fid = supabase("POST", "pixels", {
            "store_id": tienda["id"], "pixel_id": pid,
            "name": NOMBRE, "all_funnels": False})[0]["id"]
        print(f"  registrado en `pixels`: {fid}")

    # --- colgarlo del embudo ---------------------------------------------------
    emb = supabase("GET", f"funnels?slug=eq.{CHECKOUT}&select=id,pixel_ids")[0]
    ids = list(dict.fromkeys((emb["pixel_ids"] or []) + [fid]))
    supabase("PATCH", f"funnels?id=eq.{emb['id']}", {"pixel_ids": ids})
    print(f"  colgado del embudo «{CHECKOUT}»: pixel_ids = {ids}")

    print(f"""
  LISTO.

    pixel de Meta   {pid}
    fila en `pixels` {fid}

  Falta el token de la API de Conversiones, que no pasa por aqui:
    1. Events Manager > «{NOMBRE}» > Configuracion > Generar token de acceso
    2. python3 conectar-pixel.py        (lo pide a ciegas y lo guarda cifrado)

  Y en crear-campana-biologia.py:  PIXEL = "{pid}"
""")


if __name__ == "__main__":
    main()
