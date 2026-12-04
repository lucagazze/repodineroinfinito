// La moneda en la que un checkout le cobra a un comprador.
//
// ESTA PRUEBA EXISTE POR UN 404 QUE NADIE VIO DURANTE SEMANAS.
//
// Los mercados son de la TIENDA y los precios son del PRODUCTO, así que un
// mercado puede exigir una moneda que el embudo no tiene. Pasó de verdad:
// `financestudylab` tiene el mercado AR → ARS y el kit en inglés sólo tiene
// precio en dólares, así que **un comprador argentino veía un 404** en vez de
// un checkout. No había error en ningún panel: la página simplemente no podía
// cotizar y hacía `notFound()`.
//
// Lo que se guarda acá es que la moneda elegida SIEMPRE sea una en la que ese
// producto se puede cobrar, cayendo a dólares — que es lo que ya ve cualquier
// país sin mercado propio.
//
//   npm run test:moneda
import test from "node:test";
import assert from "node:assert/strict";

// `pricing` arrastra `db.ts`, que tira al importarse si falta el entorno.
// Mismo apaño que scripts/test-product-cols.mjs: esta prueba no consulta nada.
process.env.SUPABASE_URL ||= "https://test.invalid";
process.env.SUPABASE_SERVICE_KEY ||= "sin-uso-en-esta-prueba";

const { monedaDelCheckout } = await import("../src/lib/pricing.ts");

/** Un CheckoutData con lo mínimo que mira la función. */
const checkout = (precios, markets = [], settings = {}) => ({
  funnel: { settings },
  main: { product_prices: precios },
  markets,
});

// Sin ARS a propósito: es el caso real. `priceFor` no puede convertir a una
// moneda sin tipo de cambio, y ahí es donde se caía.
const TASAS = { USD: 1, GBP: 0.75, EUR: 0.9 };
const MERCADOS = [
  { currency: "ARS", countries: ["AR"] },
  { currency: "GBP", countries: ["GB", "GG", "JE", "IM"] },
];

test("el caso real: mercado en pesos, producto sólo en dólares", () => {
  // El kit en inglés de financestudylab, tal como está en la base.
  const kit = checkout([{ currency: "USD", amount: 17 }], MERCADOS, { locale: "en" });
  assert.equal(monedaDelCheckout(kit, "AR", TASAS), "USD",
    "un argentino tiene que poder comprar: antes esto resolvía ARS y la página hacía notFound()");
  assert.notEqual(monedaDelCheckout(kit, "AR", TASAS), "ARS");
});

test("donde el mercado SÍ se puede cobrar, manda el mercado", () => {
  const kit = checkout([{ currency: "USD", amount: 17 }, { currency: "GBP", amount: 13.99 }], MERCADOS);
  assert.equal(monedaDelCheckout(kit, "GB", TASAS), "GBP", "no se pisa el precio cargado a mano");
  // Y también cuando el precio no está cargado pero se puede convertir.
  const soloUsd = checkout([{ currency: "USD", amount: 17 }], MERCADOS);
  assert.equal(monedaDelCheckout(soloUsd, "GB", TASAS), "GBP", "con tipo de cambio, se convierte");
});

test("un país sin mercado propio paga en dólares, como siempre", () => {
  const kit = checkout([{ currency: "USD", amount: 17 }], MERCADOS);
  assert.equal(monedaDelCheckout(kit, "US", TASAS), "USD");
  assert.equal(monedaDelCheckout(kit, null, TASAS), "USD");
});

test("la moneda fija de la oferta manda, salvo que el producto no la tenga", () => {
  const conArs = checkout([{ currency: "ARS", amount: 26900 }, { currency: "USD", amount: 17 }], MERCADOS, { currency: "ARS" });
  assert.equal(monedaDelCheckout(conArs, "GB", TASAS), "ARS", "la fija le gana al mercado");

  // Una moneda fija que el producto no tiene es una configuración rota. Antes
  // eso era un 404 para TODO el mundo; ahora se cobra en dólares y el control
  // de salud es el que tiene que gritar.
  const rota = checkout([{ currency: "USD", amount: 17 }], MERCADOS, { currency: "ARS" });
  assert.equal(monedaDelCheckout(rota, "GB", TASAS), "USD");
});

test("un producto sin ningún precio no inventa una moneda", () => {
  // El que llama sigue haciendo 404: quoteFrom no va a poder cotizar igual.
  const vacio = checkout([], MERCADOS);
  assert.equal(monedaDelCheckout(vacio, "AR", TASAS), "USD");
  assert.equal(monedaDelCheckout({ funnel: { settings: {} }, main: null, markets: MERCADOS }, "AR", TASAS), "USD");
});
