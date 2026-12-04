#!/usr/bin/env python3
"""Que pasaria HOY si alguien de estos paises intenta comprar.

PARA QUE SIRVE. Antes de abrir un mercado hay que saber dos cosas: que numero
ve el comprador, y que numero le cobra la tarjeta. Cuando no coinciden, el
embudo pierde en el ultimo paso y no se nota en ningun panel. Ya paso dos
veces -- el IVA oculto del checkout (mostraba £13,99 y cobraba £16,79) y el del
post-pago-- y las dos veces se descubrio tarde.

LO QUE MIDE, Y DE DONDE SALE CADA COSA:
  mostrado   del checkout en vivo, pidiendolo como si uno estuviera en ese pais
  declarado  de `src/lib/vat.ts`, que solo lista paises con un cobro real que
             lo confirme
  real       del IVA que la ley de ese pais aplica a un libro electronico,
             verificado el 02/12/2026 contra la tabla de la EIBF (enero 2026)
             y, en Dinamarca, contra la ley (Lov nr. 1001 de 17/11/2026)

UN PAIS ESTA LISTO cuando lo mostrado ya incluye lo que se va a cobrar. Si
`vat.ts` no conoce el pais, el checkout muestra el neto y la pasarela suma lo
suyo despues: eso es rojo, por mas que la pagina cargue bien.

NO CONFUNDIR LAS DOS COLUMNAS DE LA DERECHA. «e-book» es lo que la ley aplica
a un libro; «estandar» es lo que se aplica si el producto NO califica como
libro. Hoy no sabemos cual usa Whop -- en el Reino Unido usa el estandar sobre
un producto que la ley tiene al 0%-- y por eso hasta que conteste hay que
suponer la columna cara.

  python3 mercados-europa.py
"""
import json
import re
import sys
import urllib.error
import urllib.request

CHECKOUT = "https://pay.physicsstudylab.com/c/physicsstudylab/maths-illustrated"

# (pais, nombre, IVA estandar, IVA de libro electronico, nota)
PAISES = [
 ("GB", "Reino Unido",   0.20, 0.00, "0% desde 1/5/2020 (SI 2020/459)"),
 ("DK", "Dinamarca",     0.25, 0.25, "0% recien desde 1/7/2027 (Lov 1001/2026)"),
 ("SE", "Suecia",        0.25, 0.06, ""),
 ("CZ", "Chequia",       0.21, 0.00, "exencion con derecho a deduccion, §71i"),
 ("IT", "Italia",        0.22, 0.04, "EXIGE ISBN; sin ISBN es el 22%"),
 ("NL", "Paises Bajos",  0.21, 0.09, "la suba a 21% se derogo en 2025"),
 ("BE", "Belgica",       0.21, 0.06, ""),
]


def declarado():
    """Las tasas que la app conoce, leidas del propio modulo."""
    import pathlib
    t = (pathlib.Path(__file__).parent / "src/lib/vat.ts").read_text(encoding="utf-8")
    bloque = re.search(r"const TASAS[^=]*=\s*\{(.*?)\n\};", t, re.S)
    if not bloque:
        sys.exit("  no pude leer TASAS de src/lib/vat.ts; cambio de forma?")
    return {k: float(v) for k, v in re.findall(r"(\w{2}):\s*([\d.]+)", bloque.group(1))}


def mirar(pais):
    """El checkout, pedido como si uno estuviera ahi."""
    url = f"{CHECKOUT}?preview=1&pais={pais}"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            h = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}"
    except Exception as e:                                   # noqa: BLE001
        return None, str(e)[:40]
    # la linea de impuesto, si existe
    imp = re.search(r"(VAT|Moms|IVA|DPH|btw|BTW|TVA)\s*\((\d{1,2})\s*%\)", h)
    # el importe del principal
    pr = re.search(r"Maths Illustrated[^<]{0,80}?</[^>]+>.{0,400}?"
                   r"((?:£|€|DKK|SEK|CZK)\s?[\d.,]+)", h, re.S)
    return (imp.group(2) if imp else None), (pr.group(1).replace("\xa0", " ") if pr else "?")


def main():
    dec = declarado()
    print(f"\n  tasas que la app declara: {dec or 'ninguna'}\n")
    print(f"  {'pais':<14}{'mostrado':<12}{'linea IVA':<11}{'declara':<9}"
          f"{'e-book':<8}{'estandar':<10}{'estado'}")
    print("  " + "-" * 84)
    rojos = []
    for cod, nombre, est, ebook, nota in PAISES:
        pct, precio = mirar(cod)
        d = dec.get(cod)
        if d is None:
            estado = "ROJO · muestra neto, la tarjeta sumara despues"
            rojos.append(nombre)
        elif abs(d - est) < 1e-9 and ebook < est:
            estado = f"AMARILLO · cobra {est:.0%} y la ley del libro dice {ebook:.0%}"
        else:
            estado = "ok"
        print(f"  {nombre:<14}{precio:<12}{(pct + '%') if pct else '—':<11}"
              f"{(f'{d:.0%}' if d is not None else '—'):<9}"
              f"{ebook:<8.0%}{est:<10.0%}{estado}")
        if nota:
            print(f"  {'':<14}{nota}")
    print()
    if rojos:
        print(f"  NO ABRIR todavia: {', '.join(rojos)}.")
        print("  El checkout les muestra el precio neto y Whop le suma el impuesto")
        print("  despues. Es el mismo defecto que ya costo pauta dos veces.\n")
        return 1
    print("  Todos los paises muestran lo que se cobra.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
