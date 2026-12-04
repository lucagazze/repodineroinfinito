import { NextRequest, NextResponse, after } from "next/server";
import { pasarelaDePedido } from "@/lib/pasarela";
import type Stripe from "stripe";
import { stripeForStore } from "@/lib/stripe";
import { db, getProductById } from "@/lib/db";
import { getRates, priceFor, toMinor } from "@/lib/fx";
import { resolveChain } from "@/lib/postpurchase";
import { orderChargeable, recordUpsell, aceptarUpsellDePrueba } from "@/lib/upsell";
import { cobrarGuardada, conexionDe } from "@/lib/whop";
import { orderRefColumn } from "@/lib/order-ref";
import { hojaWhop } from "@/lib/upsell-sheet";

export const runtime = "nodejs";

/**
 * Cobro de una oferta post-compra.
 *
 * 1. Reutiliza el medio que el comprador dejó guardado en el checkout
 *    (`setup_future_usage`): tarjeta (Apple Pay / Google Pay incluidos), Link,
 *    Amazon Pay, Cash App… el que sea. Si pide un paso más (3DS, o la
 *    redirección de Amazon Pay) devuelve 202 `requires_action` con el client
 *    secret; las redirecciones vuelven a la misma oferta con
 *    `upsell_return=1`, y la página registra el cobro.
 * 2. Si no hay nada guardado, o reutilizarlo falla, crea un PaymentIntent
 *    nuevo SIN confirmar y devuelve `needs_payment` con su client secret: la
 *    oferta abre una hoja de pago (Stripe Elements) para que pague como quiera.
 *    Nunca un error genérico cuando el comprador quiere pagar.
 *
 * El importe y el producto los decide el servidor (metadata del PI);
 * /api/upsell/confirm y el webhook registran solo lo que Stripe dice cobrado.
 *
 * Cuerpo: { sessionId, productSlug, returnUrl?, fresh?, cancelPi? }
 *   fresh    → saltear la reutilización (ya falló en el navegador).
 *   cancelPi → un intento anterior de este pedido que quedó a medias.
 */
export async function POST(req: NextRequest) {
  const body = (await req.json().catch(() => ({}))) as {
    sessionId?: string; productSlug?: string; returnUrl?: string; fresh?: boolean; cancelPi?: string;
  };
  const { sessionId, productSlug } = body;
  if (!sessionId || !productSlug) {
    return NextResponse.json({ error: "Faltan datos" }, { status: 400 });
  }

  // La orden es la fuente de verdad, no el query string.
  //
  // La columna y el valor los resuelve `orderRefColumn`, la MISMA funcion que
  // usa la pagina. Aca habia una copia de dos lineas que no le ponia el
  // prefijo `whop:`, asi que con Whop no encontraba el pedido y contestaba
  // 403: la oferta se veia y el cobro no salia nunca.
  const ref = String(sessionId);
  const { col, value: refValor } = orderRefColumn(ref);
  const { data: order } = await db
    .from("orders")
    .select("id,store_id,funnel_id,pp_funnel_id,provider,stripe_customer,currency,country,status,email,whop_member_id,whop_payment_method_id")
    .eq(col, refValor)
    .maybeSingle();

  if (!order) return NextResponse.json({ error: "Pedido no válido" }, { status: 403 });

  // Compra de PRUEBA del panel: se registra el renglón y no se toca ninguna
  // pasarela. Antes devolvía 403 y el recorrido se cortaba justo en el paso
  // que hay que mirar.
  if (order.status === "test") {
    const ok = await aceptarUpsellDePrueba(order.id, String(productSlug));
    return ok
      ? NextResponse.json({ ok: true, product: productSlug, method: "prueba" })
      : NextResponse.json({ reason: "declined" }, { status: 409 });
  }

  // CON QUE PASARELA SE COBRA: lo dice el PEDIDO, no la tienda.
  //
  // Antes esto se adivinaba -- «¿la tienda tiene Whop conectado? entonces
  // Whop» -- y funcionaba por casualidad mientras solo hubiera dos pasarelas.
  // Con una tercera conectada, un comprador que pago por Mercado Pago habria
  // recibido un intento de cobro contra una tarjeta guardada en Whop que no
  // existe, y habria fallado en silencio con el dinero de por medio.
  //
  // `orders.provider` ya se guarda desde fulfill.ts y esta poblado en todos los
  // pedidos: solo habia que leerlo.
  if (pasarelaDePedido(order) === "whop") {
    const whop = await conexionDe(order.store_id);
    if (!whop) {
      // El pedido se cobro por Whop y la tienda ya no lo tiene conectado. Caer
      // a Stripe aqui seria cobrarle a otra tarjeta: mejor parar y que quede
      // en los registros.
      console.error("[upsell] pedido de Whop sin conexion de Whop:", order.id);
      return NextResponse.json({ error: "Pasarela no disponible" }, { status: 503 });
    }
    return cobrarConWhop(req, body, order, whop);
  }

  // LO MISMO QUE ARRIBA, PARA LA TERCERA PASARELA.
  //   El arreglo del 26/10/2026 distinguia «Whop o lo demas», y mientras hubo
  //   dos pasarelas «lo demas» era Stripe. Con Mercado Pago conectado deja de
  //   serlo: un comprador que pago por Mercado Pago caia aqui y se le intentaba
  //   cobrar por Stripe -- exactamente el fallo que ese arreglo describe.
  //
  //   Se para en seco en vez de intentar: cobrar el post-pago sobre una tarjeta
  //   guardada en Mercado Pago necesita «Pagos automaticos» (MIT), que pide
  //   autorizacion de su equipo comercial y todavia no la tenemos. Hasta que
  //   exista, un pedido de Mercado Pago NO tiene post-pago de un clic, y decirlo
  //   es mucho mejor que cobrarle a una tarjeta que no es la suya.
  if (pasarelaDePedido(order) === "mercadopago") {
    console.error("[upsell] pedido de Mercado Pago: el cobro con tarjeta guardada todavia no existe:", order.id);
    return NextResponse.json({ error: "Pasarela no disponible" }, { status: 503 });
  }

  const { stripe, livemode } = await stripeForStore(order.store_id);
  if (!orderChargeable(order.status, livemode)) {
    return NextResponse.json({ error: "Pedido no válido" }, { status: 403 });
  }

  // Solo se cobra lo que el funnel post-compra de ESTE pedido ofrece:
  // mandar el slug de otro producto no sirve para cobrar cualquier cosa.
  const chain = await resolveChain(order);
  const offered = chain.steps.find((p) => p.slug === productSlug);
  if (!offered) {
    return NextResponse.json({ error: "Oferta no disponible" }, { status: 404 });
  }

  const product = await getProductById(offered.id);
  // Misma moneda que el pedido: si pagó en reales, el upsell también va en reales.
  const price = product ? priceFor(product, order.currency ?? "USD", await getRates()) : null;
  if (!product || !price?.amount) {
    return NextResponse.json({ error: "Oferta sin precio" }, { status: 500 });
  }

  // ¿Ya lo compró? No cobrar dos veces si recarga la pantalla.
  const { data: dup } = await db
    .from("order_items")
    .select("id")
    .eq("order_id", order.id)
    .eq("product_id", product.id)
    .maybeSingle();
  if (dup) return NextResponse.json({ ok: true, already: true });

  const customer = order.stripe_customer ? String(order.stripe_customer) : null;
  const amount = toMinor(Number(price.amount), price.currency);
  const currency = price.currency.toLowerCase();
  const metadata = { source: "checkout-propio", order: order.id, product: product.slug, kind: "upsell" };
  const description = `Upsell — ${product.short_name}`;
  const returnUrl = safeReturnUrl(body.returnUrl, req);

  if (body.cancelPi) await cancelStale(stripe, String(body.cancelPi), order.id);

  // Si reutilizar el medio guardado no funcionó, se avisa al navegador (queda en el panel).
  let reuseFailed: { method: string; code: string } | null = null;

  // ---------------------------------------------- 1. el medio que ya dejó guardado
  if (!body.fresh && customer) {
    const pm = await savedMethod(stripe, customer);
    if (pm) {
      let intent: Stripe.PaymentIntent | null = null;
      try {
        // El comprador está en la pantalla cuando toca "sí", así que el cobro es
        // on-session: si el banco pide 3DS no se rechaza, se le muestra el
        // desafío ahí mismo. Cobrar off_session hacía fallar a casi todas las
        // tarjetas europeas, que piden autenticación en cada operación.
        intent = await stripe.paymentIntents.create({
          amount,
          currency,
          customer,
          payment_method: pm.id,
          payment_method_types: [pm.type],
          confirm: true,
          // 3DS dentro de la página para tarjetas; el resto (Amazon Pay, Cash
          // App…) redirige y vuelve a esta misma oferta.
          ...(pm.type === "card" ? { use_stripe_sdk: true } : {}),
          ...(returnUrl ? { return_url: returnUrl } : {}),
          description,
          metadata,
        });
      } catch (err) {
        const e = err as { code?: string; decline_code?: string; message?: string; payment_intent?: { id?: string } };
        console.warn("[upsell] reutilizar", pm.type, "falló:", e.code, e.decline_code, e.message);
        reuseFailed = { method: pm.type, code: e.decline_code ?? e.code ?? "error" };
        if (e.payment_intent?.id) await cancelStale(stripe, e.payment_intent.id, order.id);
      }

      if (intent?.status === "succeeded") {
        // El email sale después de responder: el comprador no espera a Brevo.
        // Si registrarlo falla, el cobro está hecho igual: lo registra el webhook
        // (nunca devolver error acá, el navegador ofrecería pagarlo de nuevo).
        await recordUpsell(order.id, intent, { stripe, defer: (task) => after(task) })
          .catch((e) => console.error("[upsell] registrar:", (e as Error).message));
        return NextResponse.json({ ok: true, product: product.slug, method: pm.type });
      }
      // Algunos medios confirman unos segundos después: la pantalla espera
      // (consulta /api/upsell/confirm) y, si tarda más, lo registra el webhook.
      if (intent?.status === "processing") {
        return NextResponse.json({ reason: "processing", pi: intent.id, method: pm.type }, { status: 202 });
      }
      if (intent?.status === "requires_action") {
        return NextResponse.json(
          { reason: "requires_action", clientSecret: intent.client_secret, pi: intent.id, method: pm.type },
          { status: 202 }
        );
      }
      // Rechazado o en otro estado: se anula y pasa a la hoja de pago.
      if (intent) {
        reuseFailed = { method: pm.type, code: intent.last_payment_error?.decline_code ?? intent.last_payment_error?.code ?? intent.status };
        await cancelStale(stripe, intent.id, order.id);
      }
    }
  }

  // ---------------------------------------------- 2. hoja de pago con cualquier medio
  try {
    const { data: store } = await db.from("stores").select("stripe_pmc").eq("id", order.store_id).maybeSingle();
    const pmc = (store as { stripe_pmc?: string | null } | null)?.stripe_pmc ?? null;
    const intent = await stripe.paymentIntents.create({
      amount,
      currency,
      ...(customer ? { customer, setup_future_usage: "on_session" as const } : {}),
      automatic_payment_methods: { enabled: true },
      // Los mismos medios que el checkout (y que la plataforma anterior).
      ...(pmc ? { payment_method_configuration: pmc } : {}),
      description,
      metadata: { ...metadata, flow: "sheet" },
    });
    return NextResponse.json(
      {
        reason: "needs_payment",
        clientSecret: intent.client_secret,
        pi: intent.id,
        amount: Number(price.amount),
        currency: price.currency.toUpperCase(),
        ...(reuseFailed ? { reuseFailed } : {}),
      },
      { status: 202 }
    );
  } catch (err) {
    const e = err as { code?: string; message?: string };
    console.error("[upsell] hoja de pago:", e.code, e.message);
    return NextResponse.json({ reason: "error", code: e.code ?? null }, { status: 500 });
  }
}

/**
 * El medio guardado a reutilizar: el más reciente del Customer (el que acaba
 * de usar en el checkout). Cualquier tipo: si no se puede confirmar así,
 * Stripe lo rechaza y el comprador paga en la hoja.
 */
async function savedMethod(stripe: Stripe, customer: string) {
  try {
    const methods = await stripe.customers.listPaymentMethods(customer, { limit: 10 });
    return [...methods.data].sort((a, b) => b.created - a.created)[0] ?? null;
  } catch (e) {
    console.warn("[upsell] medios guardados:", (e as Error).message);
    return null;
  }
}

/** Anula un intento de ESTE pedido que quedó sin cobrar (no toca nada cobrado ni de otro pedido). */
async function cancelStale(stripe: Stripe, piId: string, orderId: string) {
  if (!/^pi_[A-Za-z0-9]+$/.test(piId)) return;
  try {
    const pi = await stripe.paymentIntents.retrieve(piId);
    if (pi.metadata?.order !== orderId || pi.metadata?.kind !== "upsell") return;
    if (["requires_payment_method", "requires_confirmation", "requires_action"].includes(pi.status)) {
      await stripe.paymentIntents.cancel(pi.id);
    }
  } catch (e) {
    console.warn("[upsell] anular intento:", (e as Error).message);
  }
}

/**
 * La URL de vuelta de una redirección (Amazon Pay, Cash App, 3DS fuera de la
 * página): la oferta en la que está el comprador, en su mismo dominio.
 */
function safeReturnUrl(raw: string | undefined, req: NextRequest) {
  if (!raw) return null;
  try {
    const u = new URL(raw);
    const hosts = new Set(
      [req.headers.get("origin"), `https://${req.headers.get("x-forwarded-host") ?? ""}`, `https://${req.headers.get("host") ?? ""}`]
        .map((h) => { try { return h ? new URL(h).host : ""; } catch { return ""; } })
        .filter(Boolean)
    );
    const local = u.hostname === "localhost" || u.hostname === "127.0.0.1";
    if (!hosts.has(u.host) || !u.pathname.startsWith("/oferta/") || (u.protocol !== "https:" && !local)) return null;
    for (const k of ["payment_intent", "payment_intent_client_secret", "redirect_status", "upsell_return"]) u.searchParams.delete(k);
    u.searchParams.set("upsell_return", "1");
    return u.toString();
  } catch {
    return null;
  }
}

/**
 * El mismo upsell de 1 clic, cobrado con Whop.
 *
 * Tres diferencias con Stripe, y las tres cambian lo que se le contesta al
 * navegador:
 *
 *  1. Se cobra un PLAN, no un importe suelto: `payments.create` con tarjeta
 *     guardada exige `plan_id`. Por eso cada producto del post-pago lleva su
 *     `whop_plan_id`, y sin el no se intenta cobrar — se avisa, que es muy
 *     distinto de cobrar mal.
 *  2. El cobro es ASINCRONO. La respuesta trae el pago ABIERTO; lo que entro
 *     lo dice el webhook `payment.succeeded`. Nunca se contesta `ok: true`
 *     desde aca: seria prometerle al comprador un cobro que puede no entrar.
 *  3. La hoja de respaldo no es de Stripe. Si la tarjeta guardada falla —o si
 *     no hay ninguna— la respuesta trae `sheet`, y la pagina abre el
 *     formulario de Whop con ese importe. Lo cobra /api/upsell/whop.
 *
 *     Una excepcion a proposito: `not_available` (el producto sin plan) NO
 *     lleva hoja, aunque la hoja cobra un importe suelto y podria venderlo
 *     igual. Un escalon sin plan es un defecto de configuracion, y taparlo con
 *     la hoja lo volveria invisible mientras la venta entra — justo el patron
 *     que ya costo caro tres veces en este repo. Lo delata el control de salud
 *     (`postcompra:` en src/lib/health.ts), que avisa cada dos minutos.
 */
async function cobrarConWhop(
  req: NextRequest,
  body: { productSlug?: string; returnUrl?: string },
  order: {
    id: string; store_id: string; currency: string | null; country: string | null;
    status: string | null; email: string | null;
    whop_member_id: string | null; whop_payment_method_id: string | null;
  },
  conn: { apiKey: string; companyId: string; livemode: boolean },
) {
  if (!orderChargeable(order.status, conn.livemode)) {
    return NextResponse.json({ error: "Pedido no válido" }, { status: 403 });
  }
  const chain = await resolveChain(order as never);
  const offered = chain.steps.find((p) => p.slug === body.productSlug);
  if (!offered) return NextResponse.json({ error: "Oferta no disponible" }, { status: 404 });

  const product = await getProductById(offered.id);
  if (!product) return NextResponse.json({ error: "Oferta sin producto" }, { status: 500 });
  // Sin cast: el tipo Product declara whop_plan_id, asi que si algun dia se
  // cae de PRODUCT_COLS el compilador lo dice. El cast que habia aqui le quito
  // esa posibilidad y el post-pago estuvo sin cobrar desde el 23/10/2026.
  //
  // EL PLAN DE LA MONEDA DEL PEDIDO, y recien despues el de siempre. El cobro
  // con tarjeta guardada manda SOLO `plan_id`, sin importe: la moneda que se
  // cobra es la del plan. Con un unico plan en dolares se le mostraba GBP
  // 19,99 a un britanico y se le cobraba USD 25,99 -- la pagina de la oferta
  // usa `priceFor(product, order.currency)`.
  //
  // El `?? whop_plan_id` no es un adorno: una moneda sin plan propio tiene que
  // seguir cobrando como antes, no fallar. Un comprador que no puede pagar es
  // peor que uno que paga en otra moneda.
  const moneda = (order.currency ?? "").toUpperCase();
  const plan = (moneda && product.whop_plan_ids?.[moneda]) || product.whop_plan_id;
  if (!plan) {
    console.error("[upsell whop] producto sin whop_plan_id:", product.slug);
    return NextResponse.json({ reason: "not_available" }, { status: 409 });
  }

  // ¿Ya lo tiene? No cobrarlo dos veces si recarga.
  const { data: dup } = await db
    .from("order_items").select("id")
    .eq("order_id", order.id).eq("product_id", product.id).maybeSingle();
  if (dup) return NextResponse.json({ ok: true, already: true });

  /*
   * LA HOJA DE RESPALDO, calculada ANTES de intentar el cobro de 1 clic.
   *
   * Se arma acá y no en el `catch` por una razón de orden: el importe sale de
   * `priceFor(product, order.currency)` — el mismo neto del que sale el plan —
   * y eso exige tener el producto resuelto. Calcularlo en el camino de error
   * obligaría a repetir la resolución justo donde algo ya falló.
   *
   * Por eso también la comprobación del medio guardado bajó hasta acá: sin
   * hoja, «no hay tarjeta guardada» era el final del camino; con hoja es el
   * comienzo de otro, y para ofrecerlo hace falta el precio.
   */
  const price = priceFor(product, (order.currency ?? "USD").toUpperCase(), await getRates());
  const hoja = (reason: string) => hojaWhop({ accountId: conn.companyId, price, country: order.country, reason });

  if (!order.whop_member_id || !order.whop_payment_method_id) {
    // Compras anteriores a que se pidiera guardar la tarjeta. No es un error
    // del comprador y no se le muestra como tal: se le abre la hoja, que es la
    // única forma que tiene de comprar esto.
    const sheet = hoja("no_saved_method");
    return NextResponse.json({ reason: "no_saved_method", ...(sheet ? { sheet } : {}) }, { status: 409 });
  }

  try {
    const pago = await cobrarGuardada(conn.apiKey, {
      accountId: conn.companyId,
      planId: plan,
      memberId: order.whop_member_id,
      paymentMethodId: order.whop_payment_method_id,
      // El comprador está en la pantalla: si el banco pide 3DS se le muestra
      // ahí mismo en vez de rechazar el cobro. Whop EXIGE una vuelta cuando el
      // comprador está presente, así que si el navegador no mandó una válida se
      // cae al origen en vez de dejar que el cobro reviente por un campo vacío.
      returnUrl: safeReturnUrl(body.returnUrl, req) ?? new URL(req.url).origin,
      metadata: { source: "checkout-propio", order: order.id, product: product.slug, kind: "upsell" },
      // Reintentar el mismo botón no cobra dos veces.
      idempotencyKey: `up_${order.id}_${product.id}`,
    });
    // 202 y no 200: el dinero todavía no entró. La página espera al webhook.
    return NextResponse.json(
      { reason: "processing", pi: `whop:${pago.id}`, method: "whop" },
      { status: 202 },
    );
  } catch (err) {
    // POR QUÉ ESTO YA NO DICE «declined» Y LISTO.
    //
    // Hasta el 23/11/2026 este catch devolvía `reason: "declined"` para
    // CUALQUIER excepción: una tarjeta rechazada de verdad, un 4xx de Whop por
    // plan o member inválido, un timeout de red, y hasta los dos `throw` que
    // tiene `cobrarGuardada` cuando le falta `returnUrl` o `planId`. El motivo
    // real quedaba sólo en `console.error` — o sea en los logs de Vercel, que
    // expiran — así que en la base todo se veía igual.
    //
    // Medido ese día: 51 de 53 compradores vieron el post-pago, 9 apretaron
    // comprar, los 9 terminaron acá, y no hay forma de saber qué les pasó.
    // Una falla que no deja rastro no se puede arreglar: se adivina.
    //
    // El motivo ahora viaja al cliente, que lo anota en `site_events` como
    // `pay_error.code` y queda en la base. El status sigue siendo 409 y el
    // cliente trata cualquier `reason` desconocido igual que antes, así que
    // NO cambia el recorrido del comprador: cambia lo que podemos leer después.
    const e = err as { status?: number; body?: unknown; message?: string };
    const codigo = (e.body as { error?: { code?: string } } | null)?.error?.code;
    const motivo = e.status
      ? `whop_${e.status}${codigo ? `_${codigo}` : ""}`
      : `whop_throw_${(e.message ?? "").slice(0, 32).replace(/[^A-Za-z0-9]+/g, "_")}`;
    console.error("[upsell whop] cobro falló:", motivo, e.message);
    // Y, desde el 24/11/2026, la hoja: que la tarjeta guardada no sirva no
    // puede ser el final del camino de alguien que quiere pagar.
    const sheet = hoja(motivo);
    return NextResponse.json(
      { reason: motivo.slice(0, 60), family: "declined", ...(sheet ? { sheet } : {}) },
      { status: 409 },
    );
  }
}
