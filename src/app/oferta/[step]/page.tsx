import { redirect } from "next/navigation";
import { pasarelaDePedido } from "@/lib/pasarela";
import { withBrand } from "@/lib/brand";
import { after } from "next/server";
import { db } from "@/lib/db";
import { stripeForStore } from "@/lib/stripe";
import { conexionDe, verPago } from "@/lib/whop";
import { getRates, priceFor } from "@/lib/fx";
import { precioVisible } from "@/lib/vat";
import { resolveChain, resolveStep, afterAccept, afterDecline } from "@/lib/postpurchase";
import { orderViewable, recordUpsell } from "@/lib/upsell";
import { logUpsellEvent } from "@/lib/upsell-events";
import { findOrder, refOf } from "@/lib/order-lookup";
import { type Locale, DEFAULT_LOCALE } from "@/lib/i18n";
import { OfferScreen } from "./screen";
import { orderRef } from "@/lib/order-ref";
import { MetaPixel } from "@/components/MetaPixel";
import Track from "@/components/Track";
import { purchasePixel } from "@/lib/purchase-pixel";

export const dynamic = "force-dynamic";
export const metadata = { robots: { index: false, follow: false } };

export default async function Oferta({
  params,
  searchParams,
}: {
  params: Promise<{ step: string }>;
  searchParams: Promise<{ session_id?: string; payment_intent?: string; upsell_return?: string; payment?: string; status?: string }>;
}) {
  const { step } = await params;
  const sp = await searchParams;
  // Vuelta de una redirección de pago del upsell (Amazon Pay, Cash App…):
  // Stripe agrega ?payment_intent= del UPSELL; el pedido sigue siendo session_id.
  const upsellPi = sp.upsell_return === "1" && /^pi_[A-Za-z0-9]+$/.test(sp.payment_intent ?? "") ? sp.payment_intent! : null;
  // Lo mismo con Whop, que usa otros nombres: a la vuelta del 3DS agrega
  // `payment` y `status`. El pedido sigue siendo `session_id`, y por eso se
  // fuerza: si no, `refOf` podría tomar el id del PAGO como referencia del
  // PEDIDO en cuanto alguien cambie el orden de sus candidatos.
  const upsellWhop = sp.upsell_return === "1" && /^pay_[A-Za-z0-9]+$/.test(sp.payment ?? "") ? sp.payment! : null;
  const session_id = upsellPi || upsellWhop ? sp.session_id : refOf(sp);
  const idx = Number(step);
  if (!session_id || Number.isNaN(idx)) redirect("/");

  const order = await findOrder(session_id);
  if (!order) redirect("/");

  // Stripe se pide SOLO si hace falta: `stripeForStore` TIRA cuando la tienda
  // no lo tiene conectado, y una tienda que cobra con Whop no lo tiene. Pedirlo
  // siempre hacia que la pagina de la oferta respondiera 500 a todos los
  // compradores de esa tienda -- el post-pago entero, invisible, sin un error
  // que lo delatara en ningun panel. Medido el 22/10/2026 contra
  // financestudylab: /gracias daba 200 y /oferta/1 daba 500 para el MISMO
  // pedido.
  //
  // Solo se necesita para dos cosas: el `livemode` que decide si un pedido de
  // prueba puede "cobrar", y la vuelta de una redireccion de pago, que es un
  // camino exclusivo de Stripe.
  // La pasarela la dice el PEDIDO, no la tienda. Preguntarle a la tienda
  // funcionaba con dos pasarelas y deja de funcionar con tres: un pedido de
  // otra pasarela heredaria el `livemode` de Whop solo porque la tienda lo
  // tiene conectado.
  const whop = pasarelaDePedido(order) === "whop" ? await conexionDe(order.store_id) : null;
  const stripeCfg = whop ? null : await stripeForStore(order.store_id);
  const livemode = whop ? whop.livemode : stripeCfg!.livemode;
  // VER, no cobrar: un pedido de prueba tiene que poder recorrer estas
  // mismas paginas -- son las unicas que prueban lo que ve el comprador.
  if (!orderViewable(order.status)) redirect("/");
  void livemode;

  const chain = await resolveChain(order);
  const done = `/gracias?session_id=${session_id}&done=1`;

  const stepUrl = (i: number) => (i < 0 ? done : `/oferta/${i}?session_id=${session_id}`);

  // Si ya lo tiene (lo agarró como bump, o en un paso anterior), saltamos
  // al siguiente pendiente en vez de ofrecerle algo que acaba de comprar. Un
  // downsell solo se muestra si rechazó su OTO.
  const pending = resolveStep(chain, idx);
  if (pending < 0) redirect(done);
  if (pending !== idx) redirect(`/oferta/${pending}?session_id=${session_id}`);
  const product = chain.steps[idx];

  // ¿Volvió de pagar esta oferta con redirección? Se registra acá (el webhook
  // también lo haría) y la pantalla sigue sola al próximo paso.
  let returned: "ok" | "failed" | undefined;
  if (upsellPi && stripeCfg) {
    const { stripe } = stripeCfg;
    const pi = await stripe.paymentIntents.retrieve(upsellPi).catch(() => null);
    if (pi && pi.metadata?.order === order.id && pi.metadata?.kind === "upsell" && pi.metadata?.product === product.slug) {
      if (pi.status === "succeeded") {
        await recordUpsell(order.id, pi, { stripe, defer: (task) => after(task) })
          .catch((e) => console.error("[oferta] registrar upsell:", (e as Error).message));
      }
      returned = pi.status === "succeeded" || pi.status === "processing" ? "ok" : "failed";
    }
  }

  /*
   * VUELTA DEL 3D SECURE DE LA HOJA DE WHOP.
   *
   * No se registra nada acá, y la diferencia con Stripe es de fondo: con Whop
   * el renglón del pedido lo escribe el webhook `payment.succeeded` y NADIE
   * más (ver whop-events). Así que lo único que se decide en esta pantalla es
   * si el pago quedó en pie o no:
   *
   *   en pie  -> `settlePi`, y el navegador pregunta a nuestra base hasta que
   *              el renglón aparezca. Es el mismo cierre del cobro de 1 clic.
   *   caído   -> `returned: "failed"`, y se le vuelve a abrir la hoja.
   *
   * Se comprueba que el pago sea de ESTE pedido y de ESTE producto antes de
   * creerle a un parámetro de la barra de direcciones.
   */
  let settlePi: string | null = null;
  if (upsellWhop && whop) {
    const pago = await verPago(whop.apiKey, upsellWhop).catch(() => null);
    const meta = pago?.metadata ?? {};
    if (pago && meta.order === order.id && meta.kind === "upsell" && meta.product === product.slug) {
      settlePi = ["paid", "succeeded", "processing", "pending", "open"].includes(String(pago.status))
        ? `whop:${pago.id}` : null;
      if (!settlePi) returned = "failed";
    } else {
      // El pago no es de esta oferta: no se le dice que pagó algo que no pagó.
      returned = "failed";
    }
  }

  // Vista de la oferta: base de la tasa de aceptación del panel. Volver de un
  // 3DS no es una vista nueva: contarla inflaría el denominador de la tasa de
  // aceptación justo con los compradores que SÍ estaban pagando.
  if (!returned && !settlePi) await logUpsellEvent({ storeId: order.store_id, orderId: order.id, ppFunnelId: chain.ppFunnelId, productId: product.id, event: "view" });

  const currency = order.currency ?? "USD";
  const price = priceFor(product, currency, await getRates());
  if (!price?.amount) redirect(stepUrl(afterAccept(chain, idx)));

  // Con Whop no hay llave publica de Stripe que pasarle al navegador: la hoja
  // de pago de respaldo es de Stripe y en esa tienda no existe.
  const publishableKey = stripeCfg?.publishableKey ?? "";
  const [{ data: store }, { data: content }, px, { data: who }] = await Promise.all([
    db.from("stores").select("name,display_name,brand,guarantee_days").eq("id", order.store_id).single(),
    db.from("products").select("postcompra_page,postcompra_html").eq("id", product.id).maybeSingle(),
    purchasePixel(order),
    // País del comprador: la hoja de pago lo manda como dirección (no la pide).
    db.from("orders").select("country,number,status").eq("id", order.id).maybeSingle(),
  ]);
  const buyerCountry = (who?.country as string | null) ?? null;

  /* EL PRECIO EN PANTALLA ES EL QUE VA A PAGAR LA TARJETA, Y ESO DEPENDE DE LA
   * PASARELA.
   *
   * `priceFor` devuelve el NETO. Con Whop eso no es lo que se cobra: el plan
   * del post-pago lleva `tax_type: "exclusive"` y `collect_tax: true`, asi que
   * Whop le suma el IVA del pais ENCIMA -- un plan de 9,99 son 11,99 en la
   * tarjeta de un comprador britanico. Comprobado el 24/11/2026 leyendo los
   * planes vivos de la cuenta: los siete salen "exclusive"/true.
   *
   * Mostrar el neto repetia, del otro lado del embudo, el defecto que ya costo
   * pauta en el checkout (ver src/lib/vat.ts): un numero en pantalla que no
   * coincide con el cobro. Y el post-pago es la pantalla donde el comprador no
   * vuelve a escribir la tarjeta -- se la cobran con un clic.
   *
   * CON STRIPE EL RECARGO NO EXISTE. La app crea el PaymentIntent por el
   * importe exacto y no hay `automatic_tax` en ningun lado del repo: ahi el
   * neto SI es lo que se cobra, y sumarle el IVA a la pantalla seria crear el
   * mismo defecto al reves. Por eso la pregunta no es «la oferta lleva IVA»
   * sino «quien lo cobra», y la contesta la pasarela DEL PEDIDO, igual que el
   * `livemode` de mas arriba. Hoy los 56 pedidos pagos son de Whop.
   */
  const mostrado = precioVisible(price, buyerCountry, pasarelaDePedido(order));

  // Siempre el idioma en que compró: nunca se mezcla con el del navegador.
  const locale = ((order.locale as Locale) ?? DEFAULT_LOCALE) as Locale;

  // "Sí": el siguiente OTO pendiente. "No, gracias": el downsell de este OTO
  // si tiene uno, o el siguiente. Sin downsells, los dos van al mismo lugar.
  const next = stepUrl(afterDecline(chain, idx));
  const acceptNext = stepUrl(afterAccept(chain, idx));

  return (
    <>
      <MetaPixel pixels={px.pixels} events={px.events} />
      <Track page="oferta" order={order.id} />
      <OfferScreen
        product={product}
        content={content}
        locale={locale}
        price={mostrado}
        buyerName={(order.name as string | null) ?? null}
        orderId={order.id}
        orderNumber={orderRef({ id: order.id, number: who?.number, status: who?.status })}
        store={store ? withBrand(store, locale) : {}}
        mode={{
          kind: "live", sessionId: session_id, orderId: order.id, productSlug: product.slug, next, acceptNext, publishableKey,
          locale, productName: product.short_name || product.name, returned,
          // La cuenta de Whop NO viaja acá: la manda /api/upsell dentro de
          // `sheet`, junto con el importe, para que el navegador no tenga dos
          // fuentes de la misma verdad.
          settlePi,
          buyer: { email: (order.email as string | null) ?? null, name: (order.name as string | null) ?? null, country: buyerCountry },
        }}
      />
    </>
  );
}
