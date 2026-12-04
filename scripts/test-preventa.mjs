// La politica de reembolsos tiene que ser cierta tambien para una PREVENTA.
//
// POR QUE EXISTE ESTA PRUEBA. Las dos politicas publicadas afirmaban que todo
// se entrega al instante («delivered by email right after payment» en el sitio,
// «delivered instantly» y «digital products with immediate access» en la de la
// app). Con un producto en preventa eso es falso, y es la pagina que el
// comprador ve pegada al boton de pagar. Medido el 24/11/2026.
//
// Lo que se guarda: que exista la seccion de preventa en los cinco idiomas, que
// diga las dos cosas que la hacen justa (cancelar antes de recibir, y que el
// plazo corra desde la entrega), que el plazo NO este escrito a mano, y que las
// afirmaciones de entrega inmediata no vuelvan al documento.
//
//   npm run test:preventa
import test from "node:test";
import assert from "node:assert/strict";

process.env.SUPABASE_URL ||= "https://test.invalid";
process.env.SUPABASE_SERVICE_KEY ||= "sin-uso-en-esta-prueba";

const { legalSections, DOCS } = await import("../src/lib/catalog-texts.ts");
const LANGS = ["en", "it", "fr", "de", "es"];
const ctx = (days) => ({
  brand: "X", legalName: null, address: null, email: "soporte@x.com", phone: null,
  replyHours: null, replyText: null, days, statement: null, currency: "GBP",
  refundUrl: "https://x.com/refund-policy", usLaw: false,
});

test("la seccion de preventa esta en el documento de reembolsos", () => {
  assert.ok(DOCS.refund.includes("presale"), "no figura en DOCS.refund");
  assert.equal(DOCS.refund.indexOf("presale"), DOCS.refund.indexOf("refundFull") + 1,
    "va justo despues de la garantia: el comprador la lee en ese orden");
});

test("existe en los cinco idiomas, con sus cuatro parrafos", () => {
  for (const lang of LANGS) {
    const s = legalSections(lang, "refund", ctx(30)).find((x) => x.id === "presale");
    assert.ok(s, `falta en ${lang}`);
    assert.ok(s.title.length > 3, `${lang}: sin titulo`);
    assert.equal(s.paras.length, 4, `${lang}: ${s.paras.length} parrafos, no 4`);
    for (const p of s.paras) assert.ok(p.length > 60, `${lang}: parrafo corto`);
  }
});

test("el plazo sale de days, no esta escrito a mano", () => {
  for (const lang of LANGS) {
    for (const d of [14, 30, 60]) {
      const s = legalSections(lang, "refund", ctx(d)).find((x) => x.id === "presale");
      const junto = s.paras.join(" ");
      assert.ok(junto.includes(String(d)), `${lang}: con days=${d} no aparece el ${d}`);
      if (d !== 30) assert.ok(!junto.includes(" 30 "), `${lang}: con days=${d} sigue diciendo 30`);
    }
  }
});

test("dice las dos cosas que hacen justa una preventa", () => {
  // Sin esto la preventa se come la ventana de garantia mientras el comprador espera.
  const cancelar = { en: /cancel for a full refund at any time/i, it: /annullare in qualsiasi momento/i,
    fr: /annuler à tout moment/i, de: /jederzeit und ohne Angabe von Gründen stornieren/i,
    es: /cancelar en cualquier momento/i };
  const desdeEntrega = { en: /counted from the day the file is delivered/i, it: /dal giorno in cui il file viene consegnato/i,
    fr: /à partir du jour de la livraison/i, de: /ab dem Tag der Lieferung/i,
    es: /desde el día en que se entrega el archivo/i };
  for (const lang of LANGS) {
    const junto = legalSections(lang, "refund", ctx(30)).find((x) => x.id === "presale").paras.join(" ");
    assert.match(junto, cancelar[lang], `${lang}: no ofrece cancelar antes de recibir`);
    assert.match(junto, desdeEntrega[lang], `${lang}: el plazo no corre desde la entrega`);
  }
});

test("la entrega inmediata no se afirma en ninguna parte del documento", () => {
  const prohibidas = [
    /delivered instantly/i, /with immediate access/i, /immediate access\./i,
    /consegnati subito/i, /accesso immediato/i,
    /livrés immédiatement/i, /accès immédiat/i,
    /sofort geliefert/i, /sofortigem Zugang/i,
    /entregados al instante/i, /acceso inmediato/i,
  ];
  for (const lang of LANGS) {
    const todo = legalSections(lang, "refund", ctx(30)).map((s) => `${s.title} ${s.paras.join(" ")}`).join("\n");
    for (const re of prohibidas) assert.doesNotMatch(todo, re, `${lang}: el documento afirma ${re}`);
  }
});
