#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sube el reel italiano a Meta, PAUSADO, en campania y conjunto propios.

POR QUE CAMPANIA PROPIA Y NO EL CBO DE UK
  El CBO ingles reparte entre anuncios que compiten por el mismo pais. Un
  anuncio italiano ahi competiria por impresiones britanicas y no se podria
  leer: ni su CPM ni su margen serian de Italia.

POR QUE ESTE CREATIVO
  Medido el 03/12 sobre gasto de Meta contra plata real de la base: de los
  nueve anuncios de la campania UK solo reel 1 vende, confirmado dos veces con
  el mismo video -- `04-reel1-el-libro` 1,44x y `08-reel1-libro-ad` 1,42x. Los
  otros seis vendieron CERO con USD 150 y `05-reel4` pierde a 0,81x. Por eso el
  creativo de un mercado nuevo es ese traducido: nunca se estrena pais y
  creativo a la vez.

POR QUE UN SOLO TITULAR Y NO TRES
  Los planes de ZA y AU suben tres. Aqui no: `03-ANUNCIOS.md` lo dice y la
  razon es aritmetica -- con cinco ventas no se distingue cual funciono. Un
  anuncio por mercado hasta que haya volumen.

EL DESTINO LLEVA www A PROPOSITO
  `physicsstudylab.com/matematica` devuelve 308 a www. Un clic pago no deberia
  gastar un salto de redireccion: medido, con www da 200 directo.

NO SE ENCIENDE NADA. El anuncio nace PAUSED y la campania tambien. Asignarle la
identidad de Instagram por interfaz es lo que lo activa, y eso lo hace Bruno.
"""
import importlib.util, json, pathlib, subprocess, sys

# LA UE EXIGE DECIR QUIEN PAGA Y QUIEN SE BENEFICIA (norma DSA). Sin esto el
# conjunto no se crea: Meta devuelve «Indica la persona u organizacion que se
# promociona». Sudafrica y Australia no lo piden, por eso el plan de ZA/AU no
# lo trae y este si. El nombre SE PUBLICA en el anuncio y en la biblioteca
# publica de Meta, asi que no se inventa: es el que la tienda ya le muestra al
# comprador en el checkout y en las landings, confirmado por Bruno el
# 04/12/2026. `LEGAL_NAME` esta vacio en la configuracion.
DSA = "Physics Study Lab"

RAIZ = pathlib.Path(__file__).parent
VIDEOS = pathlib.Path.home() / "Documents" / "physicstudylab-videos"

# --- la puerta del reel corre ANTES de tocar Meta -------------------------
g = subprocess.run([sys.executable, str(VIDEOS / "scripts/maths_it_gate.py")],
                   capture_output=True, text=True, cwd=VIDEOS)
print(g.stdout.strip() or g.stderr.strip())
if g.returncode != 0:
    sys.exit("la puerta del reel esta en rojo: no subo nada")

spec = importlib.util.spec_from_file_location("c", RAIZ / "campanas-za-au.py")
mod = importlib.util.module_from_spec(spec)
_a = sys.argv[:]; sys.argv = ["x", "--listar"]
try: spec.loader.exec_module(mod)
except SystemExit: pass
sys.argv = _a

CUERPO_IT = (
    "La matematica spiegata come non l'hai mai vista: disegnata.\n\n"
    "36 concetti, ognuno su due pagine affiancate. A sinistra perché è vero, "
    "con la ragione accanto a ogni riga. A destra il disegno, sei schede brevi "
    "e una verifica rapida prima di girare pagina.\n\n"
    "95 pagine A4, fatte per essere stampate e scritte sopra.")

PLAN_IT = dict(
    clave="it-maths", nombre="IT | CBO | Maths Illustrated | 2026-12",
    paises=["IT"], presupuesto=15, edad=(16, 30), pixel=mod.PIXEL_MATHS,
    video=VIDEOS / "out/maths-1-it.mp4",
    destino="https://www.physicsstudylab.com/matematica",
    pie="Due pagine per concetto. Niente tabelle di punti.",
    cuerpo=CUERPO_IT,
    titulares=["36 concetti, disegnati"])

def conjunto_en(campania):
    """El conjunto, con la declaracion DSA que `mod.crear` no sabe poner."""
    ok, a = mod.meta("POST", f"{mod.ACT}/adsets", {
        "name": "IT | Broad", "campaign_id": campania, "status": "PAUSED",
        "billing_event": "IMPRESSIONS", "optimization_goal": "OFFSITE_CONVERSIONS",
        "dsa_beneficiary": DSA, "dsa_payor": DSA,
        "attribution_spec": json.dumps([
            {"event_type": "CLICK_THROUGH", "window_days": 7},
            {"event_type": "VIEW_THROUGH", "window_days": 1}]),
        "promoted_object": json.dumps({
            "pixel_id": PLAN_IT["pixel"], "custom_event_type": "PURCHASE"}),
        "targeting": json.dumps({
            "geo_locations": {"countries": PLAN_IT["paises"]},
            "age_min": PLAN_IT["edad"][0], "age_max": PLAN_IT["edad"][1],
            "targeting_automation": {"advantage_audience": 0}})})
    return (a["id"] if ok else None), a


if __name__ == "__main__":
    ensayo = "--crear" not in sys.argv
    # La campania ya quedo creada en el intento que fallo por el DSA.
    CAMPANIA = "120248725998610519"
    if ensayo:
        print(f"\n  campania existente {CAMPANIA}, se le agrega conjunto IT | Broad")
        print(f"  dsa_beneficiary / dsa_payor: {DSA}")
        mod.crear(PLAN_IT, ensayo=True)
        sys.exit()
    adset, det = conjunto_en(CAMPANIA)
    if not adset:
        sys.exit(f"    ERROR conjunto: {det}")
    print(f"    conjunto {adset}")
    ok, vid = mod.subir_video(PLAN_IT["video"])
    if not ok:
        sys.exit(f"    ERROR subiendo el video: {vid}")
    print(f"    video    {vid}")
    thumb = mod.miniatura(vid)
    if not thumb:
        sys.exit("    ERROR: Meta no genero miniatura; sin ella el creativo se rechaza")
    mod.crear_anuncios(PLAN_IT, adset, vid, thumb)
    sys.exit()
    mod.crear(PLAN_IT, ensayo=ensayo)
    if ensayo:
        print("\n  (ensayo. Con --crear escribe en Meta, todo PAUSADO)")
