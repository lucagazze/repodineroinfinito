import { toMinor } from "@/lib/minor";
import { withVat } from "@/lib/vat";

/**
 * Los datos de la hoja de pago de respaldo de una oferta post-compra, cuando la
 * tienda cobra con Whop.
 *
 * EXISTE PARA QUE ESTE CÁLCULO TENGA UNA PUERTA.
 *
 * La hoja cobra un importe EN LÍNEA (`cobrarConToken`), no un plan. Y con Whop
 * el importe que viaja a la pasarela es el NETO: Whop le suma el impuesto del
 * país encima, igual que hace con `tax_type: "exclusive"` de un plan. Está
 * medido contra cobros reales (13,99 → 16,79 en el Reino Unido, ver
 * src/lib/vat.ts).
 *
 * De ahí los DOS números, que es lo único que este archivo hace:
 *
 *   amountCents → el NETO. Es lo que se le manda a Whop.
 *   shown       → el BRUTO. Es lo que se le muestra al comprador, y es el
 *                 mismo número que ya muestra la página de la oferta.
 *
 * MANDAR EL BRUTO SERÍA COBRAR IMPUESTO SOBRE IMPUESTO: £9,99 netos se verían
 * como £11,99 y la tarjeta pagaría £14,39. Es un error de una sola línea, no se
 * ve en pantalla hasta que alguien mira el resumen de la tarjeta, y por eso va
 * con prueba propia (scripts/test-upsell-sheet.mjs).
 *
 * MOSTRAR EL NETO sería el defecto que se arregló el 24/11/2026 del lado de la
 * página: un número en pantalla que no es el que se cobra.
 */
export type HojaWhop = {
  kind: "whop";
  /** biz_…: la cuenta de Whop que sirve los campos de la tarjeta. */
  accountId: string;
  currency: string;
  /** NETO en unidades menores. Lo que viaja a Whop, que le suma el impuesto. */
  amountCents: number;
  /** BRUTO. Lo que paga la tarjeta y lo único que se le muestra. */
  shown: number;
  /** Por qué se abrió la hoja. Queda en site_events, no se le muestra. */
  reason: string;
};

export function hojaWhop(args: {
  accountId: string | null | undefined;
  price: { currency: string; amount: number | null } | null;
  country: string | null | undefined;
  reason: string;
}): HojaWhop | null {
  const neto = Number(args.price?.amount ?? 0);
  // Sin cuenta o sin precio no hay hoja: es mejor que la página ofrezca seguir
  // sin el extra que abrir un formulario que no va a poder cobrar.
  if (!args.accountId || !args.price || !(neto > 0)) return null;
  const currency = args.price.currency.toUpperCase();
  return {
    kind: "whop",
    accountId: args.accountId,
    currency,
    amountCents: toMinor(neto, currency),
    shown: withVat(neto, args.country),
    reason: args.reason.slice(0, 60),
  };
}
