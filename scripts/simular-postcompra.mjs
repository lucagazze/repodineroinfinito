/*
 * Que ve despues de pagar el que NO se llevo bumps, el que se llevo uno, y el
 * que se llevo TODOS.
 *
 * POR QUE EXISTE. La regla de la casa (src/lib/guia.ts, punto 4) dice que al
 * menos un nivel tiene que ser algo que ningun bump de, porque si no, quien
 * compra todos los bumps no ve nada. Eso no se ve mirando la tabla `pp_steps`:
 * hay que recorrer la cadena con `owned` = lo que sale del checkout, que es lo
 * que hace el pedido real. El 02/12/2026 el post-pago de biologia tenia un
 * solo nivel y su producto era tambien el bump #1: el que se llevaba los cinco
 * bumps no veia ninguna oferta.
 *
 * USA LA LOGICA REAL, no una copia. `simulate` y `firstPending` son los mismos
 * que corre /api/upsell y la pagina de la oferta. Una copia parecida da verde
 * mientras el comprador se va -- ya pasó dos veces en este repo.
 *
 * Solo LEE. No crea pedidos ni cobra nada.
 *
 *   node --experimental-strip-types --import ./scripts/ts-resolve.mjs \
 *        scripts/simular-postcompra.mjs biology-illustrated
 */
import fs from "node:fs";
import path from "node:path";

// Las claves salen de .env.local, igual que en `next dev`. No se imprimen.
const env = path.join(import.meta.dirname, "..", ".env.local");
for (const l of fs.readFileSync(env, "utf8").split("\n")) {
  if (!l.includes("=") || l.startsWith("#")) continue;
  const [k, ...v] = l.split("=");
  if (!process.env[k]) process.env[k] = v.join("=").trim();
}

const slug = process.argv[2];
if (!slug) { console.error("  falta el slug del checkout"); process.exit(2); }

const { db } = await import("../src/lib/db.ts");
const { simulate, firstPending } = await import("../src/lib/postpurchase.ts");

const { data: f } = await db.from("funnels")
  .select("id,store_id,slug,main_product_id,funnel_items(role,product_id)")
  .eq("slug", slug).single();
if (!f) { console.error(`  no existe el checkout ${slug}`); process.exit(2); }

const bumps = (f.funnel_items ?? []).filter((i) => i.role === "bump");
const { data: prods } = await db.from("products").select("id,slug")
  .in("id", bumps.map((b) => b.product_id));
const nombre = new Map((prods ?? []).map((p) => [p.id, p.slug]));

console.log(`\ncheckout  ${slug}`);
console.log(`bumps     ${bumps.length}: ${bumps.map((b) => nombre.get(b.product_id)).join(", ")}\n`);

const casos = [
  ["sin bumps", []],
  ...(bumps.length ? [[`con 1 bump (${nombre.get(bumps[0].product_id)})`, [bumps[0].product_id]]] : []),
  ...(bumps.length > 1 ? [[`con los ${bumps.length} bumps`, bumps.map((b) => b.product_id)]] : []),
];

// Una cadena APAGADA A PROPOSITO no es una cadena rota. Sin esta distincion,
// el post-pago de quimica -- apagado el 02/12/2026 con la tienda -- sale en
// rojo cada vez que se corre esto, y un rojo que se espera deja de mirarse.
const apagada = (await simulate(f.store_id, f.id, [], { full: true, includePaused: true })).paused;
if (apagada) {
  console.log("  La cadena esta APAGADA. No se le ofrece nada a nadie, a proposito.\n");
  process.exit(0);
}

let malo = false;
for (const [etiqueta, ids] of casos) {
  const vista = await simulate(f.store_id, f.id, ids);          // lo que se le ofrece
  const full = await simulate(f.store_id, f.id, ids, { full: true });
  // `firstPending` devuelve un INDICE, y -1 si no hay ninguno. El primer paso
  // es el indice 0, que es falsy: tratarlo como objeto imprimia «(nada)» justo
  // para el comprador que SI ve una oferta.
  const i0 = firstPending(full);
  const primero = i0 >= 0 ? full.steps[i0] : null;
  const niveles = vista.steps.filter((_, i) => vista.meta[i]?.kind === "oto");
  const linea = niveles.map((p, i) => `${p.slug}`).join(" -> ") || "NINGUNA OFERTA";
  const marca = niveles.length ? "ok   " : "FALLA";
  if (!niveles.length) malo = true;
  console.log(`  ${marca} ${etiqueta.padEnd(34)} ${niveles.length} nivel(es): ${linea}`);
  console.log(`        arranca en: ${primero ? primero.slug : "(nada)"}`);
}

console.log(malo
  ? "\n  NO PASA: hay un comprador que no ve ninguna oferta.\n"
  : "\n  PASA: todos los compradores ven al menos un nivel.\n");
process.exit(malo ? 1 : 0);
