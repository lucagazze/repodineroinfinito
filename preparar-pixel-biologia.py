#!/usr/bin/env python3
"""Crea la fila del pixel de biologia y la cuelga del embudo. SIN TOKEN.

Esto es lo que va ANTES de conectar-pixel.py, que hace un PATCH sobre una fila
que tiene que existir -- si no existe contesta «no encontre el pixel en la
tienda» y no guarda nada.

EL TOKEN NO PASA POR ACA NI POR EL CHAT. Este script solo necesita el ID del
pixel, que son digitos y no es un secreto. El token se pega despues, a ciegas,
en el prompt oculto de conectar-pixel.py, que mide largo y forma antes de
preguntarle a Meta.

    python3 preparar-pixel-biologia.py 1234567890123456
    python3 preparar-pixel-biologia.py 1234567890123456 --crear
"""
import argparse, importlib.util, json, pathlib, re, sys

RAIZ = pathlib.Path(__file__).parent
TIENDA = "physicsstudylab"
EMBUDO = "biology-illustrated"
NOMBRE = "Biology Study Lab"


def main(pixel, ensayo):
    if not re.fullmatch(r"\d{10,20}", pixel):
        sys.exit(f"  «{pixel}» no es un ID de pixel: son solo digitos (15 o 16).")

    tienda = SB("GET", f"stores?slug=eq.{TIENDA}&select=id")
    if not tienda:
        sys.exit(f"  no encuentro la tienda {TIENDA}")
    store_id = tienda[0]["id"]

    # Que no haya ya uno: dos filas con el mismo pixel dejan a la mitad de los
    # embudos apuntando a una y a la otra, y nadie se entera.
    ya = SB("GET", f"pixels?store_id=eq.{store_id}&pixel_id=eq.{pixel}&select=id,name")
    emb = SB("GET", f"funnels?slug=eq.{EMBUDO}&select=id,pixel_ids")
    if not emb:
        sys.exit(f"  no encuentro el embudo {EMBUDO}")
    emb = emb[0]

    print(f"\n### pixel de biologia")
    print(f"    tienda   {TIENDA}")
    print(f"    pixel    {pixel}  («{NOMBRE}»)")
    print(f"    embudo   {EMBUDO}  (pixel_ids ahora: {emb['pixel_ids']})")
    if ya:
        print(f"    la fila YA existe: {ya[0]['id']}  («{ya[0]['name']}»). No se duplica.")
    if ensayo:
        return print("\n    [ensayo: no se escribio nada]")

    if ya:
        fila_id = ya[0]["id"]
    else:
        r = SB("POST", "pixels", {"store_id": store_id, "pixel_id": pixel,
                                  "name": NOMBRE, "all_funnels": False})
        fila_id = r[0]["id"] if isinstance(r, list) and r else None
        if not fila_id:
            sys.exit(f"  no pude crear la fila: {r}")
        print(f"    fila creada {fila_id}")

    ids = list(dict.fromkeys((emb["pixel_ids"] or []) + [fila_id]))
    SB("PATCH", f"funnels?id=eq.{emb['id']}", {"pixel_ids": ids})
    print(f"    embudo actualizado: pixel_ids = {ids}")

    print(f"""
    AHORA EL TOKEN, que no pasa por el chat:

      TIENDA={TIENDA} PIXEL={pixel} python3 conectar-pixel.py

    Pega el token en el prompt oculto. No se ve nada al pegar: es a proposito.
    Despues, el codigo de prueba en null, o las compras de CAPI van a «Eventos
    de prueba» y NO cuentan como conversiones.""")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pixel")
    ap.add_argument("--crear", action="store_true")
    a = ap.parse_args()
    s = importlib.util.spec_from_file_location("p", RAIZ / "crear-pixel-107.py")
    m = importlib.util.module_from_spec(s)
    _a = sys.argv[:]; sys.argv = ["x", "--ver"]
    try: s.loader.exec_module(m)
    except SystemExit: pass
    sys.argv = _a
    SB = m.supabase
    main(a.pixel, ensayo=not a.crear)
