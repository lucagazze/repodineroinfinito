// La hoja de pago de respaldo de Whop: NETO al cobro, BRUTO a la pantalla.
//
// ESTA PRUEBA EXISTE PORQUE EL ERROR ES DE UNA LÍNEA Y NO SE VE.
//
// La hoja cobra un importe en línea y Whop le suma el impuesto encima, igual
// que a un plan `tax_type: "exclusive"`. Entonces hay dos números y es muy
// fácil mandar el que no va:
//
//   mandar el BRUTO  -> impuesto sobre impuesto: la pantalla dice £11,99 y la
//                       tarjeta paga £14,39. Nadie lo ve hasta el resumen.
//   mostrar el NETO  -> el defecto que se arregló el 24/11/2026 del lado de la
//                       página: un número en pantalla que no es el que se cobra.
//
// Las dos cosas pasan la compilación, las dos se ven bien en la pantalla y las
// dos sólo aparecen comparando el cobro real contra lo que decía la oferta.
//
//   npm run test:hoja
import test from "node:test";
import assert from "node:assert/strict";
import { hojaWhop } from "../src/lib/upsell-sheet.ts";

const GB = { accountId: "biz_x", country: "GB", reason: "whop_402_card_declined" };

test("Reino Unido: se cobra el neto y se muestra el bruto", () => {
  const h = hojaWhop({ ...GB, price: { currency: "GBP", amount: 9.99 } });
  assert.equal(h.amountCents, 999, "a Whop va el NETO en unidades menores");
  assert.equal(h.shown, 11.99, "en pantalla, el bruto");
  assert.notEqual(h.amountCents, 1199, "mandar el bruto sería cobrar impuesto sobre impuesto");
  assert.equal(h.currency, "GBP");
  assert.equal(h.kind, "whop");
  assert.equal(h.accountId, "biz_x");
});

test("los importes de los planes de química, al centavo", () => {
  // Los mismos que tienen los planes creados el 24/11/2026: si la hoja cobrara
  // otra cosa que el plan, el mismo producto saldría distinto según el camino.
  for (const [neto, bruto] of [[29.99, 35.99], [9.99, 11.99], [39.99, 47.99]]) {
    const h = hojaWhop({ ...GB, price: { currency: "GBP", amount: neto } });
    assert.equal(h.amountCents, Math.round(neto * 100));
    assert.equal(h.shown, bruto);
  }
});

test("donde la pasarela no suma impuesto, los dos números coinciden", () => {
  const us = hojaWhop({ accountId: "biz_x", country: "US", reason: "x", price: { currency: "USD", amount: 12.99 } });
  assert.equal(us.amountCents, 1299);
  assert.equal(us.shown, 12.99);

  const za = hojaWhop({ accountId: "biz_x", country: "ZA", reason: "x", price: { currency: "ZAR", amount: 219.99 } });
  assert.equal(za.amountCents, 21999);
  assert.equal(za.shown, 219.99, "sin un cobro real que lo confirme, no se inventa una tasa");
});

test("una moneda sin centavos no se multiplica por cien", () => {
  const h = hojaWhop({ accountId: "biz_x", country: "JP", reason: "x", price: { currency: "JPY", amount: 2500 } });
  assert.equal(h.amountCents, 2500);
});

test("sin cuenta o sin precio NO hay hoja", () => {
  // Abrir un formulario que no va a poder cobrar es peor que ofrecer seguir
  // sin el extra: el comprador escribe la tarjeta y se come un error.
  assert.equal(hojaWhop({ accountId: null, country: "GB", reason: "x", price: { currency: "GBP", amount: 9.99 } }), null);
  assert.equal(hojaWhop({ accountId: "biz_x", country: "GB", reason: "x", price: null }), null);
  assert.equal(hojaWhop({ accountId: "biz_x", country: "GB", reason: "x", price: { currency: "GBP", amount: 0 } }), null);
  assert.equal(hojaWhop({ accountId: "biz_x", country: "GB", reason: "x", price: { currency: "GBP", amount: null } }), null);
});

test("el motivo viaja recortado: va a site_events, no a la pantalla", () => {
  const h = hojaWhop({ ...GB, price: { currency: "GBP", amount: 9.99 }, reason: "x".repeat(200) });
  assert.equal(h.reason.length, 60);
});

// ---------------------------------------------------------------------------
// Las dos cosas de la HOJA que rompen el cobro con Whop y no se ven mirando la
// pantalla. Las dos se encontraron el 24/11/2026 renderizando la hoja de
// verdad, y las dos daban el mismo síntoma: el comprador ve el formulario,
// escribe la tarjeta y Whop se niega a confirmar con BRANDING_HIDDEN.
//
// Whop exige que su aviso de marca esté visible, y lo mide con
// checkVisibility({checkOpacity:true}) y recortando el rectángulo contra todo
// ancestro con `overflow: hidden|clip`. O sea que la rompen dos cosas que en
// cualquier otro modal son correctas:
//
//   1. animar la opacidad de entrada (mientras la animación no termina, la
//      hoja entera cuenta como invisible — y si el navegador no la adelanta,
//      no termina nunca);
//   2. frenar el scroll del fondo con `body { overflow: hidden }`.
//
// Esto se guarda leyendo el archivo como texto a propósito: es CSS y una
// decisión de DOM, no algo que se pueda invocar y comparar.
import { readFileSync } from "node:fs";
const FUENTE = readFileSync(new URL("../src/app/oferta/[step]/PaySheet.tsx", import.meta.url), "utf8");
// Sin comentarios: los de este archivo CITAN el defecto («no usar
// body.style.overflow»), así que mirarlos haría saltar la puerta sobre la
// explicación en vez de sobre el código. Pasó en el primer intento.
const HOJA = FUENTE.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");

test("la entrada de la hoja no anima la opacidad", () => {
  const keyframes = HOJA.match(/@keyframes [^}]*\{[^@`]*/g) ?? [];
  assert.ok(keyframes.length > 0, "no se encontraron los keyframes: ¿cambió el archivo?");
  for (const k of keyframes) {
    assert.ok(!/opacity/.test(k), `un @keyframes anima la opacidad y eso rompe el cobro con Whop: ${k.slice(0, 80)}`);
  }
});

test("el fondo no se frena con overflow, que recorta el aviso de Whop", () => {
  assert.ok(/useBloquearFondo/.test(HOJA), "desapareció el bloqueo de fondo compartido");
  assert.ok(
    !/\.style\.overflow\w*\s*=/.test(HOJA),
    "se le asigna overflow a un elemento: si ese elemento es ancestro del aviso de Whop, recorta y el cobro muere con BRANDING_HIDDEN",
  );
  assert.ok(
    !/\bbody\s*\{[^}]*overflow\s*:\s*(hidden|clip)/.test(HOJA),
    "el CSS le pone overflow al body: mismo final",
  );
});
