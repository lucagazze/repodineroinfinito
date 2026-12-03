import { NextRequest, NextResponse } from "next/server";
import { db } from "@/lib/db";
import { trackingFrom } from "@/lib/meta";
import { bumpsQueYaTiene as cualesEsconder, loQueYaTiene } from "@/lib/ya-lo-tiene";

export const runtime = "nodejs";

/**
 * Email del comprador apenas lo escribe, antes de pagar. Sin esto no hay
 * carrito abandonado que recuperar. Solo actualiza un checkout abierto que
 * ya existe: no crea nada ni pisa uno pagado.
 *
 * Y, de paso, contesta QUE BUMPS DE ESTE CHECKOUT YA COMPRO con ese correo,
 * para que la pagina no le ofrezca un libro que ya tiene. Va acá y no en una
 * ruta nueva porque este es el unico momento del embudo en que se sabe quien
 * mira -- la pagina se dibuja sin sesion y sin correo-- y porque esta ruta ya
 * recibia ese correo: no se abre una superficie nueva.
 */

/** Los bumps de ese checkout que este correo ya pago. Nunca mas que eso. */
async function bumpsQueYaTiene(fila: { store_id: string; funnel_id: string | null }, email: string): Promise<string[]> {
  if (!fila.funnel_id) return [];
  const { data: items } = await db
    .from("funnel_items")
    .select("products(id,slug,includes,variant_of,is_library)")
    .eq("funnel_id", fila.funnel_id)
    .eq("role", "bump");
  const bumps = (items ?? []).map((i) => (i as { products: unknown }).products as
    { id: string; slug: string; includes: string[] | null; variant_of: string | null; is_library: boolean | null } | null)
    .filter((p): p is NonNullable<typeof p> => !!p);
  if (!bumps.length) return [];

  return cualesEsconder(await loQueYaTiene(fila.store_id, email), bumps);
}

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => ({}));
  const id = typeof body.checkout === "string" && /^[0-9a-f-]{36}$/.test(body.checkout) ? body.checkout : null;
  const pi = typeof body.pi === "string" && body.pi.startsWith("pi_") ? body.pi : null;
  const email = typeof body.email === "string" ? body.email.trim().toLowerCase().slice(0, 200) : "";
  if ((!id && !pi) || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    return NextResponse.json({ ok: false }, { status: 400 });
  }
  const name = typeof body.name === "string" ? body.name.trim().slice(0, 120) || null : null;
  const q = db.from("checkouts").update({ email, ...(name ? { name } : {}) }).eq("status", "open");
  await (id ? q.eq("id", id) : q.eq("stripe_payment_intent", pi!));

  /*
   * EL PRECIO DE CONTESTAR ESTO, Y EL FRENO.
   *   Decir «este correo ya compro tal libro» es, visto de afuera, una forma
   *   de preguntar por un cliente ajeno: con la ruta suelta, alguien podria
   *   ir probando correos. Por eso el conteo va contra el MISMO cubo que los
   *   intentos de cobro (`pi_rate`, 20 cada 10 minutos por IP): un comprador
   *   de verdad escribe su correo dos o tres veces y le sobra margen, y quien
   *   lo use para preguntar de a cientos se queda sin cobrar tambien.
   *   Guardar el lead NO depende de esto: el carrito abandonado se registra
   *   siempre, aunque la consulta no se conteste.
   */
  let owned: string[] = [];
  const { ip } = trackingFrom(req, body);
  const puede = await (async () => {
    if (!ip) return true;
    const desde = new Date(Date.now() - 10 * 60_000).toISOString();
    const { count } = await db.from("pi_rate").select("ip", { count: "exact", head: true })
      .eq("ip", ip).gte("at", desde);
    if ((count ?? 0) >= 20) return false;
    await db.from("pi_rate").insert({ ip });
    return true;
  })();

  if (puede) {
    const sel = db.from("checkouts").select("store_id,funnel_id").eq("status", "open").limit(1);
    const { data: fila } = await (id ? sel.eq("id", id) : sel.eq("stripe_payment_intent", pi!)).maybeSingle();
    if (fila?.store_id) {
      owned = await bumpsQueYaTiene(
        { store_id: fila.store_id as string, funnel_id: (fila.funnel_id as string | null) ?? null }, email);
      if (owned.length) console.warn("[checkout-lead] bumps que ya tiene", owned.join(","));
    }
  }

  return NextResponse.json({ ok: true, owned });
}
