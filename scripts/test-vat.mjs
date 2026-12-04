// Las tasas de src/lib/vat.ts, contra los cobros REALES de la pasarela.
//
// Esta prueba existe porque el defecto que arregla no se ve en pantalla: el
// checkout mostraba un numero y la tarjeta cobraba otro un 20 % mas alto, y
// asi estuvo dos semanas. Los dos casos britanicos de abajo son los dos unicos
// pedidos reales en libras que hubo, copiados de `orders.amount_total`.
//
//   npm run test:vat
import test from "node:test";
import assert from "node:assert/strict";
import { vatRate, vatOn, withVat, precioVisible } from "../src/lib/vat.ts";

test("Reino Unido: coincide con lo que la pasarela cobro de verdad", () => {
  assert.equal(withVat(13.99, "GB"), 16.79);                   // pedido de 1 articulo
  assert.equal(withVat(13.99 + 5.99 + 11.99 + 9.99, "GB"), 50.35); // pedido de 4
  assert.equal(vatOn(13.99, "GB"), 2.8);
  assert.equal(vatRate("GB"), 0.2);
  assert.equal(withVat(13.99, "gb"), 16.79, "el codigo de pais no distingue mayusculas");
});

test("donde la pasarela no suma nada, el numero no se toca", () => {
  assert.equal(withVat(17.99, "US"), 17.99);  // medido
  assert.equal(withVat(25.9, "AU"), 25.9);    // medido
  assert.equal(withVat(299.99, "ZA"), 299.99, "sin un cobro real que lo confirme, no se inventa");
  assert.equal(withVat(50, null), 50);
  assert.equal(withVat(50, "XX"), 50);
});

// ---------------------------------------------------------------------------
// El precio que se MUESTRA en el post-pago.
//
// Esta puerta existe porque el mismo defecto volvio del otro lado del embudo:
// la pagina de la oferta mostraba el neto y el plan de Whop cobra el bruto, asi
// que un comprador britanico veia 9,99 y la tarjeta pagaba 11,99. Nadie lo
// sufrio por una razon incomoda -- el cobro post-pago nunca salio, ver
// upsell_events: 0 aceptados sobre 51 vistas-- y se encontro al ir a crear los
// planes que faltaban (24/11/2026).
//
// Lo que la puerta tiene que distinguir, y por eso prueba LAS DOS pasarelas:
// con Whop el bruto es correcto y con Stripe es un error. Una prueba que solo
// mirara Whop pasaria igual con la funcion cableada a «sumar siempre».
test("el precio visible depende de QUIEN cobra el impuesto", () => {
  const neto = { amount: 9.99, compare_at: 13.99, currency: "GBP" };

  // Whop suma el IVA encima del plan: la pantalla tiene que decir el bruto.
  const whop = precioVisible(neto, "GB", "whop");
  assert.equal(whop.amount, 11.99);
  assert.equal(whop.compare_at, 16.79, "el tachado se convierte igual, o el % de ahorro miente");
  assert.equal(whop.currency, "GBP", "no se pierde el resto del precio");

  // Stripe cobra el importe exacto: sumarlo en pantalla seria el defecto al reves.
  assert.deepEqual(precioVisible(neto, "GB", "stripe"), neto);
  assert.deepEqual(precioVisible(neto, "GB", null), neto, "sin pasarela conocida, no se toca");

  // Donde la pasarela no suma nada, Whop tampoco cambia el numero.
  assert.deepEqual(precioVisible({ amount: 12.99, compare_at: null }, "US", "whop"),
                   { amount: 12.99, compare_at: null });

  // Los siete planes de quimica creados el 24/11/2026, al precio de su ficha.
  assert.equal(precioVisible({ amount: 29.99, compare_at: null }, "GB", "whop").amount, 35.99);
  assert.equal(precioVisible({ amount: 219.99, compare_at: null }, "ZA", "whop").amount, 219.99);
});
