#!/usr/bin/env python3
"""Sacar la pauta de maths del creativo que pierde y dejarla en el que gana.

EL PROBLEMA, MEDIDO. La campania «UK & USA | CBO | Maths Illustrated» es CBO
con un solo conjunto: Meta reparte los 35 USD/dia entre los tres anuncios
vivos segun lo que ELLA cree que convierte. En los ultimos 7 dias le dio el
88 % del presupuesto al unico que pierde plata.

Gasto de Meta contra ingreso NETO REAL de la base (`net_amount`, despues de la
comision de la pasarela), atribuido por el `utm_content` que guarda cada
pedido, no por lo que declara Meta. Tipos de cambio del 27-29/11/2026
coincidentes en tres fuentes (GBP 0,7625 / MXN 19,566 / HKD 7,8295 /
ZAR 17,352 por dolar):

    ULTIMOS 7 DIAS (23-29/11)        gasto   ingreso  ped   CPA real   retorno
      05-reel4-pagina-primero       205,99    125,87    4      51,50     0,61x
      08-reel1-libro-ad              22,38     62,94    2      11,19     2,81x
      09-reel3-formula-ad             4,91      0,00    0          —     0,00x
      TOTAL                         233,28    188,81                     0,81x

    LA SEMANA ANTERIOR (16-22/11)   211,01    315,78                     1,50x

O sea: la campania paso de 1,50x a 0,81x, y el cambio no fue el publico ni la
landing. Fue que el 22/11 el reel 4 saco dos ventas seguidas, el CBO le dio
todo, y desde entonces el reel 1 -- el que devuelve 2,81 dolares por dolar --
entrega con 2 a 5 dolares por dia. El reel 4 lleva tres dias (27, 28 y 29)
con ~84 USD gastados y cero ventas.

VIDA ENTERA DE CADA CREATIVO (todo lo que gasto la campania desde el 2/11):

      04-reel1-el-libro             328,23    476,26   19      17,28     1,45x
      08-reel1-libro-ad             163,30    301,09    7      23,33     1,84x
      05-reel4-pagina-primero       249,25    203,49    6      41,54     0,82x
      09-reel3-formula-ad            31,80      0,00    0          —     0,00x
      01-reel3-formula-sheet         17,97      0,00    0          —     0,00x
      02/03/05p/06/07 (imagenes)     44,84      0,00    0          —     0,00x

04 y 08 son EL MISMO REEL (el reel 1, «el libro»): 08 es la resubida con UTM
del 16/11. Juntos: 491,53 de gasto, 777,35 de ingreso neto, 26 pedidos, 1,58x.
Y el mejor ticket: 32,09 GBP netos promedio contra 25,86 del reel 4.

QUE HACE ESTE SCRIPT. Pausa dos anuncios. No crea nada, no cambia el
presupuesto, no toca el conjunto ni el publico, no sube creativos nuevos.

  1. PAUSA 05-reel4-pagina-primero. No esta sin entrenar: es el anuncio MAS
     financiado de la campania (249,25 USD de vida, 205,99 en la ultima
     semana). Con esa plata devolvio 82 centavos por dolar.
  2. PAUSA 09-reel3-formula-ad. El reel 3 lleva dos subidas (01 y 09),
     49,77 USD y cero ventas en 27 dias.
  3. DEJA VIVO 08-reel1-libro-ad solo. Sin competencia dentro del CBO se
     queda con los 35 USD/dia, que es el regimen con el que ya funciono:
     del 19 al 21/11 gasto 103,44 a ~34/dia y devolvio 1,73x.

LO QUE NO TOCA, A PROPOSITO. 04 queda pausado: es el mismo reel que 08 y dos
copias del mismo video se roban el aprendizaje entre si. El presupuesto queda
en 35 USD/dia. El publico (GB, 18-65, broad, Advantage prendido) no se toca.

EL OBJETIVO DE 10 USD DE CPA ES INALCANZABLE y conviene corregirlo. El neto
promedio por pedido britanico es 23,56 GBP = 30,90 USD sobre 28 pedidos: ESE
es el punto de equilibrio. Un CPA de 10 USD pide 3,1x, que esta oferta no hizo
nunca. La campania entera de noviembre corrio a CPA 27,82 -> 1,17x. Objetivo
razonable: 24 USD (1,3x de margen); linea de corte: 31 USD.

Uso:
    python3 concentrar-maths-en-reel1.py            # ensayo: dice que haria
    python3 concentrar-maths-en-reel1.py --aplicar  # lo hace
    python3 concentrar-maths-en-reel1.py --revertir # vuelve atras
"""
import argparse, importlib.util, pathlib, sys

RAIZ = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta = mod.meta

CAMP = "120248252407750519"
APAGAR = {
    "05-reel4-pagina-primero": "249,25 USD de vida -> 0,82x; 205,99 esta semana -> 0,61x",
    "09-reel3-formula-ad":     "49,77 USD entre sus dos subidas, 0 ventas en 27 dias",
}
DEJAR = "08-reel1-libro-ad"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--revertir", action="store_true")
    a = ap.parse_args()
    if a.aplicar and a.revertir:
        sys.exit("elegi uno")

    ok, d = meta("GET", f"{CAMP}/ads",
                 {"fields": "id,name,status,effective_status", "limit": 60})
    if not ok:
        return print(f"no pude listar los anuncios: {d}")

    quiero = "ACTIVE" if a.revertir else "PAUSED"
    tocados, vivos = 0, []

    for ad in sorted(d["data"], key=lambda x: x["name"]):
        n = ad["name"]
        if n == DEJAR:
            vivos.append(ad)
            if ad["status"] != "ACTIVE":
                print(f"  ATENCION  {n} esta {ad['status']}, y es el que tiene que quedar vivo")
            continue
        if n not in APAGAR:
            continue
        if ad["status"] == quiero:
            print(f"  ya esta    {n}  ({ad['status']})")
            continue
        print(f"  {'PAUSO' if quiero == 'PAUSED' else 'PRENDO'}      {n}  — {APAGAR[n]}")
        tocados += 1
        if a.aplicar or a.revertir:
            ok, r = meta("POST", ad["id"], {"status": quiero})
            print(f"             {'OK' if ok else 'ERROR: ' + str(r)}")

    if not (a.aplicar or a.revertir):
        print(f"\nENSAYO. {tocados} anuncio(s) cambiarian. Nada tocado.")
        print(f"Queda entregando: {', '.join(x['name'] for x in vivos) or 'NINGUNO'}")
        print("Para hacerlo: python3 concentrar-maths-en-reel1.py --aplicar")
        return

    ok, d = meta("GET", f"{CAMP}/ads",
                 {"fields": "name,status,effective_status", "limit": 60})
    print("\nestado despues:")
    for ad in sorted(d["data"], key=lambda x: x["name"]):
        if ad["status"] == "ACTIVE" or ad["name"] in APAGAR or ad["name"] == DEJAR:
            print(f'  {ad["name"]:28s} {ad["status"]:8s}/{ad["effective_status"]}')


if __name__ == "__main__":
    main()
