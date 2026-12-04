#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sube los cuatro reels europeos a Meta, PAUSADOS, campania y conjunto propios.

Holanda, Dinamarca, Suecia y Chequia. Mismo molde que `subir-maths-italia.py`,
que ya dejo Italia montada el 04/12/2026.

POR QUE CAMPANIA PROPIA POR PAIS Y NO UNA SOLA EUROPEA
  Un CBO reparte entre anuncios que compiten por el mismo pais. Cuatro paises
  en una campania se roban impresiones entre si y despues no se puede leer
  cual funciono: ni el CPM ni el margen serian de ningun mercado en concreto.
  Son cuatro idiomas y cuatro IVAs distintos; se miden por separado.

POR QUE ESTE CREATIVO Y NO UNO NUEVO
  Medido el 03/12 sobre gasto de Meta contra plata real de la base: de los
  nueve anuncios de la campania UK solo reel 1 vende, confirmado dos veces con
  el mismo video -- 1,44x y 1,42x -- contra seis que vendieron CERO con USD 150.
  Nunca se estrena pais y creativo a la vez.

POR QUE UN SOLO TITULAR POR MERCADO
  Con cinco ventas no se distingue cual de tres titulares funciono. Un anuncio
  por mercado hasta que haya volumen. Lo mismo que se hizo en Italia.

EL DESTINO LLEVA www A PROPOSITO
  Sin www las cuatro rutas devuelven 308. Medido: con www, 200 directo.

LA UE EXIGE DECIR QUIEN PAGA Y QUIEN SE BENEFICIA (norma DSA)
  Sin eso el conjunto no se crea: Meta devuelve «Indica la persona u
  organizacion que se promociona». Sudafrica y Australia no lo piden. El
  nombre SE PUBLICA en el anuncio y en la biblioteca publica de Meta, asi que
  no se inventa: es el que la tienda ya le muestra al comprador, confirmado
  por Bruno el 04/12/2026 para Italia. `LEGAL_NAME` esta vacio en la config.

NO SE ENCIENDE NADA. Campania, conjunto y anuncio nacen PAUSED. Asignar la
identidad de Instagram por interfaz es lo que los activa, y eso lo hace Bruno.

    python3 subir-maths-europa.py            # ensayo, no escribe
    python3 subir-maths-europa.py --crear    # escribe en Meta, todo PAUSADO
    python3 subir-maths-europa.py --crear nl # uno solo
"""
import importlib.util, json, pathlib, subprocess, sys

DSA = "Physics Study Lab"
RAIZ = pathlib.Path(__file__).parent
VIDEOS = pathlib.Path.home() / "Documents" / "physicstudylab-videos"

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a

# El cuerpo, el pie y el titular salen de la landing de cada mercado, no de una
# traduccion mia: es la misma promesa que lee quien hace clic.
PLANES = {
 "nl": dict(
   clave="nl-maths", nombre="NL | CBO | Maths Illustrated | 2026-12",
   paises=["NL"], destino="https://www.physicsstudylab.com/wiskunde",
   video=VIDEOS/"out/maths-1-nl.mp4", conjunto="NL | Broad",
   titulares=["36 begrippen, getekend"],
   pie="Twee bladzijden per begrip. Geen cursus, geen opgavenbundel.",
   cuerpo=("Wiskunde uitgelegd zoals je het nog nooit hebt gezien: getekend.\n\n"
           "Zesendertig begrippen, elk op twee bladzijden naast elkaar. Links de "
           "reden waarom het waar is, met de verklaring naast elke regel. Rechts "
           "de tekening, zes korte kaarten en een snelle controle voordat je "
           "omslaat.\n\n"
           "95 bladzijden A4, gemaakt om te printen en in te schrijven.")),
 "da": dict(
   clave="da-maths", nombre="DK | CBO | Maths Illustrated | 2026-12",
   paises=["DK"], destino="https://www.physicsstudylab.com/matematik",
   video=VIDEOS/"out/maths-1-da.mp4", conjunto="DK | Broad",
   titulares=["36 begreber, tegnet"],
   pie="To sider pr. begreb. Ikke et kursus.",
   cuerpo=("Matematik forklaret, som du aldrig har set det: tegnet.\n\n"
           "Seksogtredive begreber, hvert på to modstående sider. Venstre side "
           "forklarer, hvorfor det er sandt. Højre side tegner det, med seks korte "
           "kort og en hurtig kontrol, før du bladrer videre.\n\n"
           "95 sider A4, sat op til at blive printet og skrevet i.")),
 "sv": dict(
   clave="sv-maths", nombre="SE | CBO | Maths Illustrated | 2026-12",
   paises=["SE"], destino="https://www.physicsstudylab.com/matte",
   video=VIDEOS/"out/maths-1-sv.mp4", conjunto="SE | Broad",
   titulares=["36 begrepp, ritade"],
   pie="Ett uppslag per begrepp. Ingen kurs.",
   cuerpo=("Matematik förklarad som du aldrig sett den: ritad.\n\n"
           "Trettiosex begrepp, ett uppslag var. Vänster sida ger skälet till att "
           "det är sant. Höger sida ritar det, med sex korta kort och en snabb "
           "kontroll innan du bläddrar vidare.\n\n"
           "95 sidor A4, gjorda för att skrivas ut och skrivas i.")),
 "cs": dict(
   clave="cs-maths", nombre="CZ | CBO | Maths Illustrated | 2026-12",
   paises=["CZ"], destino="https://www.physicsstudylab.com/matematika",
   video=VIDEOS/"out/maths-1-cs.mp4", conjunto="CZ | Broad",
   titulares=["36 pojmů, nakreslených"],
   pie="Dvoustrana na pojem. Ne kurz.",
   cuerpo=("Matematika vysvětlená tak, jak jsi ji ještě neviděl: nakreslená.\n\n"
           "Třicet šest pojmů, každý na vlastní dvoustraně. Vlevo stojí důvod, proč "
           "to platí. Vpravo je kresba, šest krátkých karet a rychlá kontrola, než "
           "otočíš stranu.\n\n"
           "95 stran A4, udělaných k vytištění a k popsání.")),
}
for p in PLANES.values():
    p.update(presupuesto=15, edad=(16, 30), pixel=mod.PIXEL_MATHS)

# Lo que quedo creado el 04/12/2026. Con `--rehacer-anuncio` se reemplaza SOLO
# el anuncio dentro de estos conjuntos, sin volver a crear campania ni conjunto
# (que ya estan verificados con su declaracion DSA).
MONTADO = {"nl": ("120248727078570519", "120248727078780519"),
           "da": ("120248727085240519", "120248727085420519"),
           "sv": ("120248727098070519", "120248727098310519"),
           "cs": ("120248727102500519", "120248727102700519")}


def conjunto_en(campania, plan):
    """El conjunto, con la declaracion DSA que `mod.crear` no sabe poner."""
    ok, a = mod.meta("POST", f"{mod.ACT}/adsets", {
        "name": plan["conjunto"], "campaign_id": campania, "status": "PAUSED",
        "billing_event": "IMPRESSIONS", "optimization_goal": "OFFSITE_CONVERSIONS",
        "dsa_beneficiary": DSA, "dsa_payor": DSA,
        "attribution_spec": json.dumps([
            {"event_type": "CLICK_THROUGH", "window_days": 7},
            {"event_type": "VIEW_THROUGH", "window_days": 1}]),
        "promoted_object": json.dumps({
            "pixel_id": plan["pixel"], "custom_event_type": "PURCHASE"}),
        "targeting": json.dumps({
            "geo_locations": {"countries": plan["paises"]},
            "age_min": plan["edad"][0], "age_max": plan["edad"][1],
            "targeting_automation": {"advantage_audience": 0}})})
    return (a["id"] if ok else None), a


def campania_de(plan):
    ok, a = mod.meta("POST", f"{mod.ACT}/campaigns", {
        "name": plan["nombre"], "objective": "OUTCOME_SALES", "status": "PAUSED",
        "special_ad_categories": json.dumps([]),
        "daily_budget": int(plan["presupuesto"] * 100),
        "bid_strategy": "LOWEST_COST_WITHOUT_CAP"})
    return (a["id"] if ok else None), a


if __name__ == "__main__":
    crear = "--crear" in sys.argv
    pedidos = [a for a in sys.argv[1:] if a in PLANES] or list(PLANES)

    # --- la puerta del reel corre ANTES de tocar Meta ---------------------
    g = subprocess.run([sys.executable, str(VIDEOS/"scripts/maths_eu_gate.py"), *pedidos],
                       capture_output=True, text=True, cwd=VIDEOS)
    print(g.stdout.strip() or g.stderr.strip())
    if g.returncode != 0:
        sys.exit("la puerta del reel esta en rojo: no subo nada")

    faltan = [c for c in pedidos if not PLANES[c]["video"].exists()]
    if faltan:
        sys.exit(f"faltan los mp4 de: {faltan}")

    if not crear:
        print("\n  ENSAYO -- no se escribe nada en Meta\n")
        for c in pedidos:
            p = PLANES[c]
            print(f"  {c}  {p['nombre']}")
            print(f"      conjunto {p['conjunto']} · {p['paises'][0]} · "
                  f"{p['edad'][0]}-{p['edad'][1]} · USD {p['presupuesto']}/dia")
            print(f"      dsa_beneficiary / dsa_payor: {DSA}")
            print(f"      pixel {p['pixel']} PURCHASE · {p['destino']}")
            print(f"      titular «{p['titulares'][0]}» · video {p['video'].name}\n")
        print(f"  TOTAL si se encienden los {len(pedidos)}: "
              f"USD {sum(PLANES[c]['presupuesto'] for c in pedidos)}/dia")
        print("  (con --crear escribe en Meta: campania, conjunto y anuncio PAUSADOS)")
        sys.exit()

    if "--rehacer-anuncio" in sys.argv:
        for c in pedidos:
            p = PLANES[c]
            camp, adset = MONTADO[c]
            print(f"\n  == {c} ==  conjunto {adset}")
            ok, d = mod.meta("GET", f"{adset}/ads", {"fields": "id,name,status"})
            for a in d.get("data", []):
                vok, _ = mod.meta("POST", a["id"], {"status": "DELETED"})
                print(f"    anuncio viejo {a['id']} {'borrado' if vok else 'NO se pudo borrar'}")
            ok, vid = mod.subir_video(p["video"])
            if not ok: sys.exit(f"    ERROR subiendo el video: {vid}")
            print(f"    video    {vid}")
            thumb = mod.miniatura(vid)
            if not thumb: sys.exit("    ERROR: Meta no genero miniatura")
            mod.crear_anuncios(p, adset, vid, thumb)
        sys.exit()

    for c in pedidos:
        p = PLANES[c]
        print(f"\n  == {c} ==")
        camp, det = campania_de(p)
        if not camp: sys.exit(f"    ERROR campania: {det}")
        print(f"    campania {camp}")
        adset, det = conjunto_en(camp, p)
        if not adset: sys.exit(f"    ERROR conjunto: {det}")
        print(f"    conjunto {adset}")
        ok, vid = mod.subir_video(p["video"])
        if not ok: sys.exit(f"    ERROR subiendo el video: {vid}")
        print(f"    video    {vid}")
        thumb = mod.miniatura(vid)
        if not thumb:
            sys.exit("    ERROR: Meta no genero miniatura; sin ella el creativo se rechaza")
        mod.crear_anuncios(p, adset, vid, thumb)
