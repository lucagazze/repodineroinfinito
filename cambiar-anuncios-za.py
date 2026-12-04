#!/usr/bin/env python3
"""El cambio de guardia en «ZA | Broad | pixel Maths». Lo pidio Bruno.

QUE HACE. Prende los cuatro anuncios nuevos y pausa los tres viejos, en ese
orden y seguido. Los tres viejos son el mismo creativo con tres titulares; los
cuatro nuevos son esos mismos tres con etiquetas legibles, mas `04-maths1-tapa`,
que es el unico creativo de la cuenta que alguna vez vendio Maths.

POR QUE SEGUIDO Y NO EN DOS MOMENTOS. Mientras los siete estan prendidos, el
mismo anuncio compite contra su propia copia en la subasta y el CPM sube para
los dos. La ventana son segundos.

POR QUE PRENDER PRIMERO Y PAUSAR DESPUES, y no al reves: si se pausan primero
y los nuevos caen en revision, el conjunto se queda sin nada que entregar.
Prendiendo primero, lo peor que pasa son unos segundos de duplicado.

LO QUE HAY QUE MIRAR DESPUES, Y EL SCRIPT LO DICE: si los creativos nuevos
quedan en revision, el conjunto no entrega hasta que Meta apruebe. Los tres
`maths4` reusan un video YA aprobado, asi que deberian pasar rapido;
`04-maths1-tapa` lleva un render nuevo y puede tardar mas.

    python3 cambiar-anuncios-za.py            # ensayo
    python3 cambiar-anuncios-za.py --cambiar
"""
import argparse, importlib.util, pathlib, sys, time

RAIZ = pathlib.Path(__file__).parent
CONJUNTO = "120248376704050519"
PRENDER = {"120248421013100519": "01-maths4-syllabus",
           "120248421013830519": "02-maths4-papers",
           "120248421014290519": "03-maths4-95-paginas",
           "120248420938900519": "04-maths1-tapa"}
PAUSAR = {"120248376705150519": "1 · the NSC syllabus, drawn",
          "120248376704540519": "2 · Paper 1 and Paper 2",
          "120248376704990519": "3 · 95 pages you can look at"}

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a
meta = mod.meta


def estado(aid):
    ok, d = meta("GET", aid, {"fields": "name,status,effective_status"})
    if not ok: sys.exit(f"  no pude leer {aid}: {d}")
    return d


def main(ensayo):
    print(f"\n### cambio de guardia · conjunto {CONJUNTO}")
    for aid, n in PRENDER.items():
        d = estado(aid)
        print(f"   PRENDER  {n:<28} esta {d['status']}/{d['effective_status']}")
        if d["status"] != "PAUSED":
            sys.exit(f"  NO sigo: {n} no esta PAUSED. Algo cambio.")
    for aid, n in PAUSAR.items():
        d = estado(aid)
        print(f"   PAUSAR   {n:<28} esta {d['status']}/{d['effective_status']}")
        if d["status"] != "ACTIVE":
            sys.exit(f"  NO sigo: {n} no esta ACTIVE. Algo cambio.")
    if ensayo:
        return print("\n   [ensayo: no se escribio nada]\n")

    print()
    for aid, n in PRENDER.items():
        ok, r = meta("POST", aid, {"status": "ACTIVE"})
        print(f"   prendido {n:<28} {'ok' if ok else r}")
    for aid, n in PAUSAR.items():
        ok, r = meta("POST", aid, {"status": "PAUSED"})
        print(f"   pausado  {n:<28} {'ok' if ok else r}")

    time.sleep(10)
    print("\n   como queda el conjunto:")
    ok, ads = meta("GET", f"{CONJUNTO}/ads",
                   {"fields": "name,status,effective_status", "limit": "50"})
    entregando = []
    for d in sorted(ads["data"], key=lambda x: x["name"]):
        print(f"     {d['name'][:34]:<36} {d['status']}/{d['effective_status']}")
        if d["status"] == "ACTIVE" and d["effective_status"] == "ACTIVE":
            entregando.append(d["name"])
    print()
    if entregando:
        print(f"   {len(entregando)} entregando ya: {', '.join(entregando)}\n")
    else:
        print("   NINGUNO ENTREGA TODAVIA: los cuatro estan en revision y el\n"
              "   conjunto no gasta hasta que Meta apruebe. Hay que mirarlo.\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cambiar", action="store_true")
    main(ensayo=not ap.parse_args().cambiar)
