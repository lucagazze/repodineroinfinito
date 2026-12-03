
/*
 * Que bumps se le esconden a alguien que vuelve al checkout.
 *
 * Se prueba acá porque los dos errores posibles son caros y ninguno avisa:
 * esconder de menos le cobra dos veces el mismo libro a un cliente que ya
 * pago, y esconder de mas le borra de la pagina una venta legitima -- un pack
 * del que solo tiene una pieza.
 *
 * Los ids son los reales de la tienda de Physics, al 8/11/2026.
 *
 * Correr:
 *   node --experimental-strip-types --import ./scripts/ts-resolve.mjs scripts/check-bumps-ocultos.mjs
 */
// src/lib/ya-lo-tiene.ts arrastra src/lib/db.ts, que exige las claves al
// cargarse. Acá no se consulta la base -- la funcion que se prueba es pura--,
// asi que van marcadores que no sirven para conectarse a nada. Por eso el
// import es dinamico: uno normal se iza y correria antes de esto.
process.env.SUPABASE_URL ||= "https://test.invalid";
process.env.SUPABASE_SERVICE_KEY ||= "sin-uso-en-esta-prueba";
const { bumpsQueYaTiene } = await import("../src/lib/ya-lo-tiene.ts");
const SOLVED = "4a365655-4e13-4955-a040-3dbd69c73afe";   // maths-solved
const CROSS  = "098e35c9-41e4-42d7-b04a-e32fe41f6c1d";   // maths-solved-cross, variante del anterior
const CARDS  = "cards", LAST = "last", PACK = "pack";

const bump = (slug, id, extra = {}) => ({ slug, id, includes: [], variant_of: null, ...extra });
const BUMPS = [
  bump("maths-solved", SOLVED),
  bump("maths-solved-cross", CROSS, { variant_of: SOLVED }),
  bump("maths-40-cards", CARDS),
  bump("maths-last-week", LAST),
  bump("pack-de-dos", PACK, { includes: [CARDS, LAST] }),
];

/** Lo que deja `loQueYaTiene`: la compra, su base si es variante, su contenido si es pack. */
const compro = (...ids) => new Set(ids);

const casos = [
  ["sin nada comprado no se esconde nada", compro(), []],
  ["el que compro Maths Solved no ve ni el original ni la variante del otro checkout",
    compro(SOLVED), ["maths-solved", "maths-solved-cross"]],
  ["y al reves: el que lo compro barato en el cruce tampoco lo ve a precio lleno",
    compro(CROSS, SOLVED), ["maths-solved", "maths-solved-cross"]],
  ["una compra ajena no esconde nada de esto", compro("otro-libro"), []],
  ["con UNA pieza del pack, el pack SIGUE a la vista (las otras son venta legitima)",
    compro(CARDS), ["maths-40-cards"]],
  ["con las DOS piezas, el pack desaparece",
    compro(CARDS, LAST), ["maths-40-cards", "maths-last-week", "pack-de-dos"]],
  ["comprar el pack esconde el pack y sus piezas",
    compro(PACK, CARDS, LAST), ["maths-40-cards", "maths-last-week", "pack-de-dos"]],
];

let mal = 0;
for (const [que, owned, esperado] of casos) {
  const dio = bumpsQueYaTiene(owned, BUMPS);
  const ok = JSON.stringify([...dio].sort()) === JSON.stringify([...esperado].sort());
  if (!ok) { mal++; console.log(`  MAL  ${que}\n       esperaba [${esperado}] y dio [${dio}]`); }
  else console.log(`  ok   ${que}`);
}
console.log(`\n  ${casos.length - mal}/${casos.length} casos`);
process.exit(mal ? 1 : 0);
