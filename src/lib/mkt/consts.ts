import type { Locale } from "../i18n";

/**
 * Lo del email marketing que también usa el navegador (sin zod ni nada del
 * servidor, para que el panel cargue liviano).
 */

/** Los mismos idiomas que i18n.ts (copiados para no cargar todos los textos del checkout en el panel). */
export const LOCALES = ["it", "en", "es", "pt-BR", "fr", "de", "nl", "da", "sv", "cs"] as const satisfies readonly Locale[];

/**
 * La copia de arriba se queda corta en silencio: `satisfies readonly Locale[]`
 * comprueba que cada elemento SEA un idioma, no que estén TODOS. Con seis de
 * los ocho compilaba igual, y el panel ofrecía seis idiomas mientras el
 * checkout servía ocho. Esto rompe la compilación en cuanto i18n.ts agregue
 * uno que no esté acá.
 */
type IdiomaQueFalta = Exclude<Locale, (typeof LOCALES)[number]>;
const _sinIdiomasSueltos: IdiomaQueFalta extends never ? true : IdiomaQueFalta = true;
void _sinIdiomasSueltos;

export type CampaignStatus = "draft" | "scheduled" | "sending" | "paused" | "sent" | "cancelled";

export const STATUS_ES: Record<CampaignStatus, string> = {
  draft: "Borrador", scheduled: "Programada", sending: "Enviando", paused: "Pausada", sent: "Enviada", cancelled: "Cancelada",
};

export const LOCALE_ES: Record<Locale, string> = { it: "Italiano", en: "Inglés", es: "Español", "pt-BR": "Portugués", fr: "Francés", de: "Alemán", nl: "Neerlandés", da: "Danés", sv: "Sueco", cs: "Checo" };

/** El único destino posible de una prueba (regla del dueño: nunca a un cliente real). */
export const TEST_TO = process.env.TEST_EMAIL ?? "";

export const newBlockId = () => Math.random().toString(36).slice(2, 10);

export type { Locale };
