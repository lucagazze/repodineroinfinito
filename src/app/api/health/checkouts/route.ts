import { NextRequest, NextResponse } from "next/server";
import { timingSafeEqual } from "crypto";
import { db } from "@/lib/db";
import { loadCheckout } from "@/lib/checkout-data";
import { resolveSettings } from "@/lib/checkout-settings";
import { currencyFrom, quoteFrom } from "@/lib/pricing";
import { currencyCountry, getRates } from "@/lib/fx";
import { pasarelaParaComprador } from "@/lib/pasarela";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * GET /api/health/checkouts?k=HEALTH_SECRET → { checkouts: [...] }: cada
 * checkout PÚBLICO de una oferta activa (mercado activo, tienda activa y de
 * verdad, sin los links de producto suelto) con la URL que abre el comprador,
 * su landing y con qué pasarela cobra. Mismas reglas que el monitor (migración 040,
 * uptime_sync_targets). Lo usa scripts/smoke.mjs para probarlos todos.
 * Solo lecturas.
 */
type Row = {
  slug: string; market_label: string | null; name: string; checkout_host: string | null; checkout_path: string | null; landing_url: string | null;
  offers: { name: string; slug: string; active: boolean } | null;
  stores: { slug: string; domain: string | null; active: boolean; is_test: boolean; gateway: string | null; gateway_by_country: Record<string, string> | null } | null;
};

/**
 * Desde qué país ESTE checkout cotiza.
 *
 * EL PROBLEMA QUE RESUELVE. El smoke abría cada checkout desde donde corriera
 * el script. Corriéndolo desde Argentina, el kit de EE. UU. daba 404 — y con
 * razón: `currencyFrom` resuelve ARS para un argentino, el kit en inglés no
 * tiene precio en ARS y la página hace `notFound()`. O sea que el control
 * medía dónde está parado quien lo corre, no si el checkout funciona para el
 * comprador al que apunta. Medido el 24/11/2026: el único «FALLA» que quedaba
 * en deploy-safe.sh era eso, y bloqueaba todos los deploys.
 *
 * LA CUENTA ES LA DE LA PÁGINA, NO UNA PARECIDA: las mismas dos líneas de
 * src/app/c/[store]/[funnel]/page.tsx (`currencyFrom` y `quoteFrom`). Un
 * cálculo propio acá diría «anda» mientras el comprador ve un 404.
 *
 * Devuelve el primer país que cotiza; `null` si cotiza sin país (moneda fija);
 * `undefined` si no cotiza para ninguno, que es un checkout roto de verdad y
 * tiene que fallar.
 */
async function paisQueCotiza(
  store: string, funnel: string, rates: Record<string, number>,
): Promise<string | null | undefined> {
  const data = await loadCheckout(store, funnel).catch(() => null);
  if (!data) return undefined;
  const settings = resolveSettings(data.funnel.settings);
  // A PROPÓSITO NO USA `monedaDelCheckout`, que cae a USD cuando la moneda del
  // mercado no se puede cotizar. Acá la pregunta es la contraria: ¿para qué
  // país funciona la moneda DE SU MERCADO? Con el respaldo a dólares todos los
  // países cotizarían y el control no distinguiría nada.
  const cotiza = (c: string | null) =>
    !!quoteFrom(data, { currency: settings.currency || currencyFrom(data.markets, c, rates), bumpSlugs: [], rates });

  // Con moneda fija el país no cambia nada: no hace falta simular ninguno.
  if (settings.currency) return cotiza(null) ? null : undefined;

  // Primero los países de los mercados de la tienda, que son los de verdad.
  for (const m of data.markets) for (const c of m.countries ?? []) if (cotiza(c)) return c;
  // Después, un país por cada moneda en la que el producto tiene precio: así
  // entra «US» para un embudo en dólares, que no figura en ningún mercado.
  for (const pr of data.main?.product_prices ?? []) {
    const c = currencyCountry(pr.currency);
    if (c && cotiza(c)) return c;
  }
  return cotiza(null) ? null : undefined;
}

export async function GET(req: NextRequest) {
  const secret = process.env.HEALTH_SECRET ?? "";
  const k = req.nextUrl.searchParams.get("k") ?? req.headers.get("x-health-key") ?? "";
  const a = Buffer.from(k);
  const b = Buffer.from(secret);
  if (!secret || a.length !== b.length || !timingSafeEqual(a, b)) {
    return NextResponse.json({ error: "No autorizado" }, { status: 401 });
  }
  const { data, error } = await db.from("funnels")
    .select("slug,market_label,name,checkout_host,checkout_path,landing_url,offers!inner(name,slug,active),stores!inner(slug,domain,active,is_test,gateway,gateway_by_country)")
    .eq("active", true);
  if (error) return NextResponse.json({ error: error.message }, { status: 500, headers: { "cache-control": "no-store" } });
  const app = (process.env.PUBLIC_BASE_URL || process.env.NEXT_PUBLIC_SITE_URL || "").replace(/\/+$/, "");
  const rates = await getRates();
  const checkouts = await Promise.all(((data ?? []) as unknown as Row[])
    .filter((f) => f.offers?.active && f.stores?.active && !f.stores?.is_test && !f.slug.endsWith("-solo"))
    .map(async (f) => {
      const host = (f.checkout_host ?? "").replace(/^https?:\/\//, "").replace(/\/.*$/, "");
      const store = f.stores!.slug;
      const url = host && f.checkout_path ? `https://${host}${f.checkout_path}`
        : host ? `https://${host}/c/${store}/${f.slug}`
        : f.stores!.domain ? `https://${f.stores!.domain}/${f.slug}`
        : `${app}/c/${store}/${f.slug}`;
      const pais = await paisQueCotiza(store, f.slug, rates);
      return {
        name: `${f.offers!.name} (${f.market_label || f.name})`, store, funnel: f.slug, url,
        landing: f.landing_url || null,
        // CON QUÉ COBRA, PARA EL PAÍS DESDE EL QUE SE PRUEBA. Sin esto el
        // smoke no puede distinguir una tienda de Whop de una de Stripe, y le
        // exigía a las dos la llave pública de Stripe y una cotización por
        // /api/pi. En una tienda de Whop las dos fallan SIEMPRE: la llave no
        // existe y /api/pi tira al pedir `stripeForStore`. Medido el
        // 24/11/2026: 12 «FALLA» de 19.
        //
        // VA POR PAÍS Y NO POR TIENDA, y la diferencia no es teórica:
        // `financestudylab` tiene `gateway_by_country = {"AR":"mercadopago"}`,
        // así que su checkout en español cobra con Mercado Pago aunque la
        // tienda diga «whop». Informar «whop» ahí hacía que el smoke le
        // exigiera una cuenta `biz_` a una página que monta Checkout Pro y no
        // tiene ninguna credencial impresa — un «FALLA» que no significaba
        // nada. Se usa la MISMA función que usa el comprador.
        gateway: pasarelaParaComprador(f.stores, pais),
        // DESDE QUÉ PAÍS PROBARLO. `null` = cualquiera sirve; ausente = no
        // cotiza para ninguno, y entonces el smoke tiene que fallar.
        ...(pais === undefined ? {} : { pais }),
      };
    }));
  checkouts.sort((x, y) => x.name.localeCompare(y.name));
  return NextResponse.json({ checkouts }, { headers: { "cache-control": "no-store" } });
}
