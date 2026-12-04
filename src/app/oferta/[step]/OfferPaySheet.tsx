"use client";

import { PaySheet, type PaySheetProps } from "./PaySheet";
import { WhopPaySheet, type WhopPaySheetProps } from "./WhopPaySheet";

/**
 * La hoja de pago que corresponda: la de Stripe o la de Whop.
 *
 * Existe para que las dos pantallas de oferta (la plantilla y la landing HTML
 * propia) tengan UN solo punto de montaje. Cuando cada una elegía su hoja con
 * su propio condicional, agregar una pasarela significaba acordarse de los dos
 * sitios — y acordarse de los dos sitios es exactamente lo que falla.
 *
 * Nunca se muestran las dos: `useOffer` devuelve una sola, porque la pasarela
 * la decide el pedido.
 */
export function OfferPaySheet({
  stripe, whop,
}: {
  stripe: PaySheetProps | null;
  whop: WhopPaySheetProps | null;
}) {
  if (whop) return <WhopPaySheet {...whop} />;
  if (stripe) return <PaySheet {...stripe} />;
  return null;
}
