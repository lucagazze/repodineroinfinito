import { NextRequest, NextResponse } from "next/server";
import { brandFor } from "@/lib/brand";
import { db, getProductById } from "@/lib/db";
import { getRates, priceFor } from "@/lib/fx";
import { toMinor } from "@/lib/minor";
import { trackingFrom } from "@/lib/meta";
import { pasarelaDePedido } from "@/lib/pasarela";
import { findOrder } from "@/lib/order-lookup";
import { resolveChain } from "@/lib/postpurchase";
import { orderChargeable } from "@/lib/upsell";
import { cobrarConToken, conexionDe } from "@/lib/whop";
import { claveIdem } from "@/lib/whop-idem";
import { DEFAULT_LOCALE, type Locale } from "@/lib/i18n";

export const runtime = "nodejs";

/**
 * Cobra una oferta post-compra con la HOJA DE RESPALDO de Whop: el comprador
 * acaba de escribir una tarjeta en los campos aislados de Whop porque la que
 * tenía guardada no se pudo cobrar (o no tenía ninguna).
 *
 * Es el gemelo de /api/whop/pay, que hace lo mismo para el checkout, y del
 * camino `needs_payment` de /api/upsell, que hace lo mismo con Stripe. Mismas
 * defensas, en el mismo orden.
 *
 * LAS CUATRO QUE NO SE NEGOCIAN
 *
 *  1. EL IMPORTE LO CALCULA EL SERVIDOR. El navegador manda el token y qué
 *     producto, nunca cuánto. Lo que viaja a Whop es `priceFor(product,
 *     order.currency)` — el mismo neto del que sale el plan del cobro de 1
 *     clic—, y Whop le suma el impuesto encima. El `shown` que manda el
 *     navegador sólo sirve para avisar si la pantalla quedó vieja.
 *
 *  2. EL TOKEN NO ES LA TARJETA. Los datos fueron de los campos de Whop a
 *     Whop sin pasar por este servidor. Es una referencia de un solo uso, y la
 *     clave de idempotencia va atada a ella: mismo token = mismo cobro, token
 *     nuevo = cobro nuevo (ver lib/whop-idem.ts, y lo que costó no hacerlo).
 *
 *  3. LA VENTA LA REGISTRA EL WEBHOOK, no esta respuesta. Por eso la metadata
 *     lleva `kind: "upsell"` y `order`: es exactamente lo que mira
 *     whop-events para anotar el renglón en el pedido que ya existe en vez de
 *     crear un pedido nuevo. Esta ruta no escribe en order_items.
 *
 *  4. NO SE COBRA DOS VECES. Si el pedido ya tiene ese producto, se contesta
 *     que ya lo tiene y no se toca la pasarela.
 *
 * Cuerpo: { sessionId, productSlug, token, shown?, returnUrl? }
 */
export async function POST(req: NextRequest) {
  const body = (await req.json().catch(() => ({}))) as {
    sessionId?: string; productSlug?: string; token?: string; shown?: number; returnUrl?: string;
  };
  const token = typeof body.token === "string" ? body.token.slice(0, 300) : "";
  if (!body.sessionId || !body.productSlug || !token) {
    return NextResponse.json({ error: "Faltan datos" }, { status: 400 });
  }

  const order = await findOrder(String(body.sessionId));
  if (!order) return NextResponse.json({ error: "Pedido no válido" }, { status: 403 });

  // La pasarela la dice el PEDIDO, no la tienda: a un pedido que se cobró con
  // Stripe no se le cobra el upsell por Whop aunque la tienda haya migrado.
  if (pasarelaDePedido(order) !== "whop") {
    return NextResponse.json({ error: "Pedido no válido" }, { status: 403 });
  }

  const conn = await conexionDe(order.store_id);
  if (!conn) return NextResponse.json({ error: "La tienda no tiene Whop conectado" }, { status: 409 });
  if (!orderChargeable(order.status, conn.livemode)) {
    return NextResponse.json({ error: "Pedido no válido" }, { status: 403 });
  }

  // El mismo freno que el checkout: esta ruta recibe tarjetas escritas a mano,
  // así que es la superficie donde un bot prueba números robados. Sin esto la
  // cuenta de Whop se gana una revisión en un día.
  const tracking = trackingFrom(req, body as Record<string, unknown>);
  if (tracking.ip) {
    const desde = new Date(Date.now() - 10 * 60_000).toISOString();
    const { count } = await db.from("pi_rate").select("ip", { count: "exact", head: true })
      .eq("ip", tracking.ip).gte("at", desde);
    if ((count ?? 0) >= 20) {
      return NextResponse.json({ error: "Demasiados intentos, probá en unos minutos" }, { status: 429 });
    }
    await db.from("pi_rate").insert({ ip: tracking.ip });
  }

  // Sólo se puede cobrar lo que ESTA cadena le está ofreciendo a ESTE pedido.
  const chain = await resolveChain(order as never);
  const offered = chain.steps.find((p) => p.slug === body.productSlug);
  if (!offered) return NextResponse.json({ error: "Oferta no disponible" }, { status: 404 });
  const product = await getProductById(offered.id);
  if (!product) return NextResponse.json({ error: "Oferta sin producto" }, { status: 500 });

  const { data: dup } = await db
    .from("order_items").select("id")
    .eq("order_id", order.id).eq("product_id", product.id).maybeSingle();
  if (dup) return NextResponse.json({ ok: true, already: true });

  const currency = (order.currency ?? "USD").toUpperCase();
  const price = priceFor(product, currency, await getRates());
  if (!price?.amount) return NextResponse.json({ error: "Oferta sin precio" }, { status: 500 });
  const neto = Number(price.amount);
  const amount = toMinor(neto, price.currency);

  // La pantalla vieja no frena la compra, pero queda anotada: si el navegador
  // vio otro número que el que se va a cobrar, es un aviso de que algo cambió
  // entre que se dibujó la hoja y se apretó Pagar.
  const visto = Number(body.shown);
  if (visto > 0 && Math.abs(visto - neto) >= 0.005) {
    console.warn("[upsell/whop] el neto no coincide con lo que vio la hoja", product.slug, currency, visto, neto);
  }

  const { data: store } = await db.from("stores")
    .select("name,display_name,brand,default_locale").eq("id", order.store_id).maybeSingle();
  // El idioma del PEDIDO, sin mezclarlo con el del navegador: es el mismo
  // criterio que la página de la oferta («siempre el idioma en que compró»).
  // Acá sólo decide el nombre de la tienda que aparece en el resumen de la
  // tarjeta, así que un idioma distinto al de la pantalla se vería raro.
  const locale = ((order.locale as Locale | null) ?? (store?.default_locale as Locale | null) ?? DEFAULT_LOCALE) as Locale;

  try {
    const pago = await cobrarConToken(conn.apiKey, {
      accountId: conn.companyId,
      confirmationToken: token,
      currency: price.currency.toLowerCase(),
      amount,
      email: (order.email as string | null) ?? undefined,
      name: (order.name as string | null) ?? undefined,
      // La vuelta del 3D Secure: esta misma oferta. `safeReturnUrl` del cliente
      // ya la deja apuntando acá con upsell_return=1; si no llegó una válida se
      // cae al origen antes que reventar por un campo vacío.
      returnUrl: volverSeguro(body.returnUrl, req) ?? new URL(req.url).origin,
      // La tarjeta nueva queda guardada: el siguiente escalón de la cadena
      // vuelve a ser de 1 clic en vez de pedírsela de nuevo.
      setupFutureUsage: "off_session",
      // Lo que mira whop-events para anotar el renglón en el pedido que existe.
      metadata: { source: "checkout-propio", order: order.id, product: product.slug, kind: "upsell" },
      idempotencyKey: claveIdem({ checkoutId: null, confirmationToken: token, amountCents: amount, currency: price.currency }),
      descripcion: `${brandFor((store ?? {}) as never, locale)} — ${product.short_name || product.name}`,
    });

    // El dinero todavía no entró: esto dice en qué quedó el intento. Quien
    // registra la venta es el webhook payment.succeeded.
    return NextResponse.json({
      id: pago.id,
      status: pago.status,
      clientSecret: pago.client_secret ?? null,
    });
  } catch (err) {
    // El motivo REAL viaja al navegador, que lo muestra y lo anota. Un error
    // genérico en la pantalla donde alguien quiere pagar manda a cambiar de
    // tarjeta a quien sólo tenía que aprobar una verificación.
    const e = err as { status?: number; body?: unknown; message?: string };
    const codigo = (e.body as { error?: { code?: string } } | null)?.error?.code;
    const msg = (e.body as { error?: { message?: string } } | null)?.error?.message ?? e.message ?? "";
    const motivo = e.status ? `whop_${e.status}${codigo ? `_${codigo}` : ""}` : "whop_throw";
    console.error("[upsell/whop]", product.slug, motivo, msg);
    return NextResponse.json({ error: "No se pudo cobrar", code: motivo.slice(0, 60), motivo: msg.slice(0, 200) }, { status: 502 });
  }
}

/**
 * La vuelta del 3DS tiene que ser una oferta de ESTA app, nunca una dirección
 * que mandó el navegador. Copia de la de /api/upsell: se repite por tres
 * líneas en vez de exportarla y arriesgar que un cambio allá afloje esto.
 */
function volverSeguro(url: string | undefined, req: NextRequest): string | null {
  if (!url) return null;
  try {
    const u = new URL(url);
    const host = new URL(req.url).host;
    const base = process.env.PUBLIC_BASE_URL ? new URL(process.env.PUBLIC_BASE_URL).host : null;
    const local = u.hostname === "localhost" || u.hostname === "127.0.0.1";
    if (u.host !== host && u.host !== base) return null;
    if (!u.pathname.startsWith("/oferta/")) return null;
    if (u.protocol !== "https:" && !local) return null;
    for (const k of ["payment", "status", "client_secret", "upsell_return"]) u.searchParams.delete(k);
    u.searchParams.set("upsell_return", "1");
    return u.toString();
  } catch {
    return null;
  }
}
