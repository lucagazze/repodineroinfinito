/**
 * Idioma del comprador.
 *
 * Una tienda puede vender sobre todo en un país, pero la landing la abre gente de
 * cualquier lado. Elegimos idioma por `Accept-Language` y, si el checkout ya
 * ocurrió, por el país que Stripe reporta — que es más confiable que el
 * navegador cuando alguien viaja o tiene el SO en otro idioma.
 */

export const LOCALES = ["it", "en", "es", "pt-BR", "fr", "de", "nl", "da", "sv", "cs"] as const;
export type Locale = (typeof LOCALES)[number];
export const DEFAULT_LOCALE: Locale = "it";

/** País → idioma. Solo los que nos importan; el resto cae en inglés. */
const COUNTRY_LOCALE: Record<string, Locale> = {
  IT: "it", SM: "it", VA: "it",
  FR: "fr", BE: "fr", LU: "fr", MC: "fr",
  DE: "de", AT: "de", LI: "de", CH: "de",
  ES: "es", MX: "es", AR: "es", CO: "es", CL: "es", PE: "es", UY: "es", PY: "es", BO: "es", EC: "es", VE: "es",
  CR: "es", PA: "es", GT: "es", DO: "es", SV: "es", HN: "es", NI: "es",
  BR: "pt-BR", PT: "pt-BR", AO: "pt-BR", MZ: "pt-BR",
  NL: "nl",
  DK: "da",
  // Suecia es SE: «SV» de arriba es El Salvador, no sueco. Chequia es CZ, no CS.
  SE: "sv",
  CZ: "cs",
};

/** País → moneda de cobro. El resto usa USD con Adaptive Pricing. */
const COUNTRY_CURRENCY: Record<string, string> = {
  IT: "EUR", ES: "EUR", PT: "EUR", FR: "EUR", DE: "EUR", AT: "EUR",
  NL: "EUR", BE: "EUR", IE: "EUR", GR: "EUR", FI: "EUR", SK: "EUR",
  SI: "EUR", LU: "EUR", MT: "EUR", CY: "EUR", EE: "EUR", LV: "EUR", LT: "EUR",
};

export function localeFromCountry(country?: string | null): Locale {
  if (!country) return DEFAULT_LOCALE;
  return COUNTRY_LOCALE[country.toUpperCase()] ?? "en";
}

export function currencyFromCountry(country?: string | null): string {
  if (!country) return "USD";
  return COUNTRY_CURRENCY[country.toUpperCase()] ?? "USD";
}

/** Parsea Accept-Language y devuelve el primero que soportamos. */
export function localeFromHeader(header?: string | null): Locale {
  if (!header) return DEFAULT_LOCALE;
  const wanted = header
    .split(",")
    .map((part) => {
      const [tag, q] = part.trim().split(";q=");
      return { tag: tag.toLowerCase(), q: q ? parseFloat(q) : 1 };
    })
    .sort((a, b) => b.q - a.q);

  for (const { tag } of wanted) {
    if (tag.startsWith("it")) return "it";
    if (tag.startsWith("fr")) return "fr";
    if (tag.startsWith("de")) return "de";
    if (tag.startsWith("pt")) return "pt-BR";
    if (tag.startsWith("es")) return "es";
    if (tag.startsWith("en")) return "en";
  }
  return DEFAULT_LOCALE;
}

/**
 * Locale para Stripe Checkout. El tipo literal importa: Stripe tipa este
 * campo como una unión cerrada y no acepta un `string` cualquiera.
 */
export function stripeLocale(l: Locale): "it" | "en" | "es" | "pt-BR" | "fr" | "de" | "nl" | "da" | "sv" | "cs" {
  return l;
}

type Dict = {
  thanksTitle: string;
  thanksTitleNamed: string;
  ready: string;
  alsoSent: string;
  download: string;
  included: string;
  emailHelp: string;
  processing: string;
  processingBody: string;
  notFound: string;
  missingId: string;
  guarantee: (d: number) => string;
  /** upsell */
  upsellKicker: string;
  upsellAdd: string;
  upsellNo: string;
  upsellOneClick: string;
  upsellAdded: string;
  continueToDownloads: string;
  upsellFailed: string;
  /** email */
  mailSubject: (store: string) => string;
  // La pagina de la descarga directa (/d/...). Es lo ultimo que ve quien
  // compro, y hasta el 26/10/2026 estaba en español FIJO para las dos tiendas:
  // un comprador britanico con un link vencido leia «Pedido no encontrado ·
  // Revisá el link del mail» -- en español y ademas en voseo, que no es el
  // registro de ninguna de las dos.
  /** Checkout Pro se paga EN Mercado Pago: hay que avisarlo antes del botón. */
  mpAviso: string;
  dlBadLink: string;
  dlNotFound: string;
  dlCheckLink: string;
  dlRefunded: string;
  dlPending: (soporte: string) => string;
  dlNotInOrder: (soporte: string) => string;
  mailHi: (name: string | null) => string;
  mailReady: (store: string) => string;
  mailOpen: (p: string) => string;
  mailIncluded: string;
  mailFallback: string;
  mailGuarantee: (d: number) => string;
  mailOrder: string;
  mailSupport: string;
  mailPreheader: (product: string) => string;
  mailHeadline: string;
  mailThanks: (name: string | null, store: string) => string;
  mailYourOrder: string;
  mailDownload: string;
  mailInside: string;
  /** Preventa (055): la línea de la oferta y del bump, y la etiqueta del mail. */
  presaleNote: (days: number) => string;
  presaleBadge: (days: number) => string;
  /** Preventa, en el mail de entrega: reemplaza al boton de descarga, que todavia no existe. */
  mailPresaleTitle: string;
  mailPresaleBody: (days: number) => string;
  /**
   * Preventa: el asunto, el preencabezado y el titular NO pueden decir «ya esta listo».
   * Es lo primero y a veces lo unico que se lee del mail, y en una preventa es falso:
   * no hay descarga todavia. Medido el 31/10/2026 con un pedido de prueba de Maths.
   */
  mailSubjectPresale: (store: string) => string;
  mailPreheaderPresale: (product: string, days: number) => string;
  mailHeadlinePresale: string;
  mailPaid: string;
  mailGuaranteeTitle: (d: number) => string;
  mailGuaranteeBody: string;
  mailTip: string;
  recSubject: (product: string) => string;
  recPreheader: string;
  recHeadline: string;
  recBody: (product: string) => string;
  recCta: string;
  recFoot: string;
  /** checkout propio */
  ckSecure: string;
  ckBuying: (n: number) => string;
  ckPersonal: string;
  ckEmail: string;
  ckEmailHelp: string;
  ckFirstName: string;
  ckLastName: string;
  ckPhone: string;
  ckPayMethod: string;
  ckPay: (total: string) => string;
  ckProcessing: string;
  /** El banco rechazó porque pide verificar (authentication_required): mensaje claro en vez del de Stripe para programadores. */
  ckAuthRequired: string;
  /** Al volver de Klarna, Cash App, Amazon Pay… sin completar el pago. */
  ckPayNotDone: string;
  /** El formulario de la pasarela no termino de cargar (no es un pago fallido). */
  ckPayFormStuck: string;
  ckRetry: string;
  ckAddToOrder: string;
  ckAdded: string;
  ckBumpsTitle: string;
  ckExpires: (t: string) => string;
  ckSummary: string;
  ckIncludesFree: string;
  ckFree: string;
  ckTotal: string;
  /** Rotulo del impuesto que la pasarela suma (ver src/lib/vat.ts). */
  ckVat: (pct: number) => string;
  ckSave: (x: string) => string;
  ckSecurePay: string;
  ckSoldBy: string;
  ckTerms: string;
  ckPrivacy: string;
  ckRefunds: string;
  ckStatement: (name: string) => string;
  ckOrPayOther: string;
  ckSupport: string;
  ckAmountsIn: (cur: string) => string;
  ckSecureProcessed: string;
};

/**
 * El plazo de una preventa, dicho como lo diria una persona.
 *
 * DOS COSAS QUE ESTO ARREGLA. Con presale_days = 1 las plantillas decian
 * «within 1 days» y «en 1 días»: el plural estaba clavado en el texto. Y un
 * dia dicho en horas se lee como un compromiso mas firme que «1 dia», que
 * suena a redondeo de alguien que no sabe cuando.
 */
const PLAZO = {
  it: (d: number) => (d === 1 ? "24 ore" : `${d} giorni`),
  en: (d: number) => (d === 1 ? "24 hours" : `${d} days`),
  es: (d: number) => (d === 1 ? "24 horas" : `${d} días`),
  "pt-BR": (d: number) => (d === 1 ? "24 horas" : `${d} dias`),
  fr: (d: number) => (d === 1 ? "24 heures" : `${d} jours`),
  de: (d: number) => (d === 1 ? "24 Stunden" : `${d} Tagen`),
  nl: (d: number) => (d === 1 ? "24 uur" : `${d} dagen`),
  da: (d: number) => (d === 1 ? "24 timer" : `${d} dage`),
  sv: (d: number) => (d === 1 ? "24 timmar" : `${d} dagar`),
  cs: (d: number) => (d === 1 ? "24 hodin" : `${d} dnů`),
};

export const T: Record<Locale, Dict> = {
  it: {
    thanksTitle: "Grazie!",
    thanksTitleNamed: "Grazie",
    ready: "è pronto.",
    alsoSent: "Te l'abbiamo mandato anche a",
    download: "Scarica",
    included: "Incluso nel tuo ordine:",
    emailHelp:
      "Non trovi l'email? Controlla lo spam. Il link qui sopra funziona comunque.",
    processing: "Stiamo elaborando il pagamento",
    processingBody:
      "Alcuni metodi impiegano fino a 24 ore. Appena arriva, ti mandiamo l'accesso via email.",
    notFound: "Non troviamo il tuo ordine",
    missingId: "Manca l'identificativo dell'acquisto",
    guarantee: (d) => `Garanzia di ${d} giorni`,
    upsellKicker: "Offerta riservata a chi ha appena acquistato",
    upsellAdd: "Sì, aggiungilo al mio ordine",
    upsellNo: "No, grazie",
    upsellOneClick:
      "Un clic: usiamo la carta che hai appena usato. Nessun dato da reinserire.",
    upsellAdded: "Aggiunto al tuo ordine",
    continueToDownloads: "Vai ai tuoi download",
    upsellFailed: "Non siamo riusciti ad addebitare la carta. Il tuo ordine è comunque confermato.",
    mailSubject: (s) => `Il tuo download da ${s} è pronto`,
    mpAviso: "Pagherai su Mercado Pago, con carta, rate o in contanti. Poi torni qui.",
    dlBadLink: "Link non valido",
    dlNotFound: "Ordine non trovato",
    dlCheckLink: "Controlla il link della mail.",
    dlRefunded: "Questo ordine è stato rimborsato.",
    dlPending: (s) => `Il pagamento non risulta ancora accreditato. Se hai già pagato, scrivici a ${s}.`,
    dlNotInOrder: (s) => `Questo prodotto non fa parte dell’ordine. Scrivici a ${s}.`,
    mailHi: (n) => (n ? `Ciao ${n},` : "Ciao,"),
    mailReady: (s) => `Il tuo materiale da <strong>${s}</strong> è pronto.`,
    mailOpen: (p) => `Apri ${p}`,
    mailIncluded: "Incluso nel tuo ordine:",
    mailFallback: "Se il pulsante non funziona, copia questo link:",
    mailGuarantee: (d) =>
      `Garanzia di ${d} giorni per problemi reali con il prodotto: rispondi a questa email e raccontaci cosa è successo.`,
    mailOrder: "Ordine",
    mailSupport: "Serve aiuto? Rispondi a questa email.",
    mailPreheader: (p) => `${p} è pronto: aprilo da qui in un clic.`,
    mailHeadline: "Il tuo materiale è pronto",
    mailThanks: (n, s) => `${n ? `Ciao ${n}, grazie` : "Grazie"} per il tuo acquisto su ${s}.`,
    mailYourOrder: "Il tuo ordine",
    mailDownload: "Scarica",
    mailInside: "Dentro la cartella",
    presaleNote: (d) => `📦 In prevendita · ti arriva via email entro ${PLAZO.it(d)}`,
    presaleBadge: (d) => `Arriva entro ${PLAZO.it(d)}`,
    mailPresaleTitle: `Il tuo libro sta arrivando`,
    mailPresaleBody: (d) => `La tua copia è in revisione finale prima della pubblicazione. Ti arriva per email entro ${PLAZO.it(d)}, a questo stesso indirizzo: non devi fare nulla.`,
    mailSubjectPresale: (s) => `Il tuo ordine su ${s} è confermato`,
    mailPreheaderPresale: (p, d) => `${p} sta arrivando: entro ${PLAZO.it(d)}.`,
    mailHeadlinePresale: `Il tuo ordine è confermato`,
    mailPaid: "Totale pagato",
    mailGuaranteeTitle: (d) => `Garanzia di ${d} giorni`,
    mailGuaranteeBody: "Se c'è un problema reale (un file che non si apre o un contenuto diverso da quello descritto), rispondi a questa email e raccontaci cosa è successo: lo risolviamo o ti rimborsiamo. È un PDF digitale e non spediamo nulla: aspettarsi un libro stampato o cambiare idea dopo il download non danno diritto al rimborso.",
    mailTip: "Consiglio: salva la cartella sul tuo Google Drive per averla sempre con te, anche offline.",
    recSubject: (p) => `Hai lasciato ${p} nel carrello`,
    recPreheader: "Il tuo ordine è ancora lì, con lo stesso prezzo.",
    recHeadline: "Hai dimenticato qualcosa?",
    recBody: (p) => `Hai iniziato l’acquisto di ${p} ma non l’hai completato. L’abbiamo tenuto da parte per te, allo stesso prezzo.`,
    recCta: "Completa l’acquisto",
    recFoot: "Se hai avuto un problema con il pagamento, rispondi a questa email e ti aiutiamo.",
    ckSecure: "Checkout sicuro",
    ckBuying: (n) => `${n} ${n === 1 ? "persona sta acquistando" : "persone stanno acquistando"} in questo momento`,
    ckPersonal: "Dati personali",
    ckEmail: "Email",
    ckEmailHelp: "Qui riceverai il materiale subito dopo l'acquisto",
    ckFirstName: "Nome",
    ckLastName: "Cognome",
    ckPhone: "Telefono",
    ckPayMethod: "Metodo di pagamento",
    ckPay: (t) => `Paga ${t}`,
    ckProcessing: "Elaborazione…",
    ckAuthRequired: "La tua banca chiede di confermare il pagamento. Tocca di nuovo «Paga» e approva la verifica nell’app della banca, oppure usa un’altra carta.",
    ckPayNotDone: "Il pagamento non è stato completato. Riprova o scegli un altro metodo di pagamento.",
    ckPayFormStuck: "Non siamo riusciti a caricare il modulo di pagamento. Controlla la connessione e riprova.",
    ckRetry: "Riprova",
    ckAddToOrder: "+ Aggiungi al mio ordine",
    ckAdded: "✓ Aggiunto",
    ckBumpsTitle: "AGGIUNGI AL TUO ORDINE",
    ckExpires: (t) => `L’offerta scade tra ${t}`,
    ckSummary: "Riepilogo dell'ordine",
    ckIncludesFree: "INCLUDE GRATIS",
    ckFree: "GRATIS",
    ckTotal: "Totale",
    ckVat: (p) => `IVA (${p}%)`,
    ckSave: (x) => `Risparmi ${x}`,
    ckSecurePay: "Pagamento sicuro",
    ckSoldBy: "Venduto da",
    ckTerms: "Termini e condizioni",
    ckPrivacy: "Informativa sulla privacy",
    ckRefunds: "Rimborsi",
    ckStatement: (n) => `Sull’estratto conto comparirà come ${n}.`,
    ckOrPayOther: "oppure paga in un altro modo",
    ckSupport: "Assistenza",
    ckAmountsIn: (c) => `Importi in ${c}.`,
    ckSecureProcessed: "Pagamento elaborato in modo sicuro.",
  },
  en: {
    thanksTitle: "Thank you!",
    thanksTitleNamed: "Thank you",
    ready: "is ready.",
    alsoSent: "We also sent it to",
    download: "Download",
    included: "Included with your order:",
    emailHelp:
      "Email not there? Check spam. The link above works either way.",
    processing: "Your payment is being processed",
    processingBody:
      "Some methods take up to 24 hours. As soon as it clears, we email you the access.",
    notFound: "We could not find your order",
    missingId: "Missing purchase identifier",
    guarantee: (d) => `${d}-day guarantee`,
    upsellKicker: "Reserved for customers who just bought",
    upsellAdd: "Yes, add it to my order",
    upsellNo: "No, thanks",
    upsellOneClick:
      "One click: we use the card you just used. Nothing to re-enter.",
    upsellAdded: "Added to your order",
    continueToDownloads: "Go to your downloads",
    upsellFailed: "We could not charge your card. Your order is still confirmed.",
    mailSubject: (s) => `Your download from ${s} is ready`,
    mpAviso: "You’ll pay on Mercado Pago — card, instalments or cash. Then you come back here.",
    dlBadLink: "Invalid link",
    dlNotFound: "Order not found",
    dlCheckLink: "Check the link in your email.",
    dlRefunded: "This order was refunded.",
    dlPending: (s) => `The payment has not cleared yet. If you have already paid, write to us at ${s}.`,
    dlNotInOrder: (s) => `This product is not part of the order. Write to us at ${s}.`,
    mailHi: (n) => (n ? `Hi ${n},` : "Hi,"),
    mailReady: (s) => `Your material from <strong>${s}</strong> is ready.`,
    mailOpen: (p) => `Open ${p}`,
    mailIncluded: "Included with your order:",
    mailFallback: "If the button does not work, copy this link:",
    mailGuarantee: (d) =>
      `${d}-day guarantee for genuine problems with the product: reply to this email and tell us what happened.`,
    mailOrder: "Order",
    mailSupport: "Need help? Just reply to this email.",
    mailPreheader: (p) => `${p} is ready: open it from here in one click.`,
    mailHeadline: "Your material is ready",
    mailThanks: (n, s) => `${n ? `Hi ${n}, thanks` : "Thanks"} for your purchase from ${s}.`,
    mailYourOrder: "Your order",
    mailDownload: "Download",
    mailInside: "Inside the folder",
    presaleNote: (d) => `📦 Pre-order · delivered to your email within ${PLAZO.en(d)}`,
    presaleBadge: (d) => `Arrives within ${PLAZO.en(d)}`,
    mailPresaleTitle: `Your book is on its way`,
    mailPresaleBody: (d) => `Your copy is in final review before release. It arrives by email within ${PLAZO.en(d)}, at this same address — you do not have to do anything.`,
    mailSubjectPresale: (s) => `Your order from ${s} is confirmed`,
    mailPreheaderPresale: (p, d) => `${p} is on its way — within ${PLAZO.en(d)}.`,
    mailHeadlinePresale: `Your order is confirmed`,
    mailPaid: "Total paid",
    mailGuaranteeTitle: (d) => `${d}-day guarantee`,
    mailGuaranteeBody: "If something is genuinely wrong (a file won't open, or the content isn't what we describe), reply to this email and tell us what happened: we'll fix it or refund you. It's a digital PDF and nothing is shipped, so expecting a printed book or changing your mind after downloading aren't grounds for a refund.",
    mailTip: "Tip: save the folder to your Google Drive so you always have it, even offline.",
    recSubject: (p) => `You left ${p} in your cart`,
    recPreheader: "Your order is still there, at the same price.",
    recHeadline: "Did you forget something?",
    recBody: (p) => `You started buying ${p} but did not finish. We saved it for you, at the same price.`,
    recCta: "Complete your purchase",
    recFoot: "If something went wrong with the payment, reply to this email and we will help you.",
    ckSecure: "Secure checkout",
    ckBuying: (n) => `${n} ${n === 1 ? "person is buying" : "people are buying"} right now`,
    ckPersonal: "Your details",
    ckEmail: "Email",
    ckEmailHelp: "You will get your material here right after checkout",
    ckFirstName: "First name",
    ckLastName: "Last name",
    ckPhone: "Phone",
    ckPayMethod: "Payment method",
    ckPay: (t) => `Pay ${t}`,
    ckProcessing: "Processing…",
    ckAuthRequired: "Your bank needs you to confirm this payment. Tap Pay again and approve the check in your banking app, or use another card.",
    ckPayNotDone: "Your payment wasn't completed. Please try again or choose another payment method.",
    ckPayFormStuck: "We couldn't load the payment form. Check your connection and try again.",
    ckRetry: "Try again",
    ckAddToOrder: "+ Add to my order",
    ckAdded: "✓ Added",
    ckBumpsTitle: "ADD TO YOUR ORDER",
    ckExpires: (t) => `Offer expires in ${t}`,
    ckSummary: "Order summary",
    ckIncludesFree: "INCLUDES FREE",
    ckFree: "FREE",
    ckTotal: "Total",
    ckVat: (p) => `VAT (${p}%)`,
    ckSave: (x) => `You save ${x}`,
    ckSecurePay: "Secure payment",
    ckSoldBy: "Sold by",
    ckTerms: "Terms and Conditions",
    ckPrivacy: "Privacy Policy",
    ckRefunds: "Refunds",
    ckStatement: (n) => `On your statement this appears as ${n}.`,
    ckOrPayOther: "or pay another way",
    ckSupport: "Support",
    ckAmountsIn: (c) => `Amounts in ${c}.`,
    ckSecureProcessed: "Payment processed securely.",
  },
  nl: {
    thanksTitle: "Bedankt!",
    thanksTitleNamed: "Bedankt",
    ready: "is klaar.",
    alsoSent: "We hebben het ook gestuurd naar",
    download: "Downloaden",
    included: "Inbegrepen bij je bestelling:",
    emailHelp:
      "Geen e-mail ontvangen? Kijk in je spam. De link hierboven werkt in elk geval.",
    processing: "Je betaling wordt verwerkt",
    processingBody:
      "Sommige methodes duren tot 24 uur. Zodra de betaling binnen is, mailen we je de toegang.",
    notFound: "We konden je bestelling niet vinden",
    missingId: "Bestelnummer ontbreekt",
    guarantee: (d) => `${d} dagen garantie`,
    upsellKicker: "Alleen voor klanten die net iets hebben gekocht",
    upsellAdd: "Ja, voeg het toe aan mijn bestelling",
    upsellNo: "Nee, bedankt",
    upsellOneClick:
      "Eén klik: we gebruiken de kaart die je net hebt gebruikt. Je hoeft niets opnieuw in te vullen.",
    upsellAdded: "Toegevoegd aan je bestelling",
    continueToDownloads: "Naar je downloads",
    upsellFailed: "We konden je kaart niet belasten. Je bestelling blijft bevestigd.",
    mailSubject: (s) => `Je download van ${s} is klaar`,
    mpAviso: "Je betaalt via Mercado Pago — kaart, in termijnen of contant. Daarna kom je hier terug.",
    dlBadLink: "Ongeldige link",
    dlNotFound: "Bestelling niet gevonden",
    dlCheckLink: "Controleer de link in je e-mail.",
    dlRefunded: "Deze bestelling is terugbetaald.",
    dlPending: (s) => `De betaling is nog niet binnen. Heb je al betaald? Mail ons op ${s}.`,
    dlNotInOrder: (s) => `Dit product hoort niet bij deze bestelling. Mail ons op ${s}.`,
    mailHi: (n) => (n ? `Hoi ${n},` : "Hoi,"),
    mailReady: (s) => `Je materiaal van <strong>${s}</strong> is klaar.`,
    mailOpen: (p) => `${p} openen`,
    mailIncluded: "Inbegrepen bij je bestelling:",
    mailFallback: "Werkt de knop niet? Kopieer dan deze link:",
    mailGuarantee: (d) =>
      `${d} dagen garantie bij echte problemen met het product: antwoord op deze e-mail en vertel ons wat er is gebeurd.`,
    mailOrder: "Bestelling",
    mailSupport: "Hulp nodig? Antwoord gewoon op deze e-mail.",
    mailPreheader: (p) => `${p} is klaar: open het hier met één klik.`,
    mailHeadline: "Je materiaal is klaar",
    mailThanks: (n, s) => `${n ? `Hoi ${n}, bedankt` : "Bedankt"} voor je aankoop bij ${s}.`,
    mailYourOrder: "Je bestelling",
    mailDownload: "Downloaden",
    mailInside: "In de map",
    presaleNote: (d) => `Pre-order · binnen ${PLAZO.nl(d)} in je mailbox`,
    presaleBadge: (d) => `Binnen ${PLAZO.nl(d)}`,
    mailPresaleTitle: `Je boek is onderweg`,
    mailPresaleBody: (d) => `Jouw exemplaar zit in de laatste controle voor publicatie. Het komt binnen ${PLAZO.nl(d)} per e-mail op dit zelfde adres — je hoeft niets te doen.`,
    mailSubjectPresale: (s) => `Je bestelling bij ${s} is bevestigd`,
    mailPreheaderPresale: (p, d) => `${p} is onderweg — binnen ${PLAZO.nl(d)}.`,
    mailHeadlinePresale: `Je bestelling is bevestigd`,
    mailPaid: "Totaal betaald",
    mailGuaranteeTitle: (d) => `${d} dagen garantie`,
    mailGuaranteeBody: "Als er echt iets mis is (een bestand gaat niet open, of de inhoud is niet wat we beschrijven), antwoord dan op deze e-mail en vertel ons wat er is gebeurd: we lossen het op of je krijgt je geld terug. Het is een digitale PDF en er wordt niets verzonden, dus een gedrukt boek verwachten of van gedachten veranderen na het downloaden zijn geen redenen voor terugbetaling.",
    mailTip: "Tip: bewaar de map in je Google Drive, dan heb je hem altijd bij je, ook offline.",
    recSubject: (p) => `Je hebt ${p} in je winkelwagen laten staan`,
    recPreheader: "Je bestelling staat er nog, voor dezelfde prijs.",
    recHeadline: "Iets vergeten?",
    recBody: (p) => `Je begon ${p} te kopen maar maakte het niet af. We hebben het voor je bewaard, voor dezelfde prijs.`,
    recCta: "Maak je aankoop af",
    recFoot: "Ging er iets mis met de betaling? Antwoord op deze e-mail en we helpen je.",
    ckSecure: "Veilig afrekenen",
    ckBuying: (n) => `${n} ${n === 1 ? "persoon koopt" : "mensen kopen"} dit nu`,
    ckPersonal: "Je gegevens",
    ckEmail: "E-mail",
    ckEmailHelp: "Hier ontvang je je materiaal direct na het afrekenen",
    ckFirstName: "Voornaam",
    ckLastName: "Achternaam",
    ckPhone: "Telefoon",
    ckPayMethod: "Betaalmethode",
    ckPay: (t) => `Betaal ${t}`,
    ckProcessing: "Bezig…",
    ckAuthRequired: "Je bank wil dat je deze betaling bevestigt. Tik opnieuw op Betaal en keur de controle goed in je bankapp, of gebruik een andere kaart.",
    ckPayNotDone: "Je betaling is niet afgerond. Probeer het opnieuw of kies een andere betaalmethode.",
    ckPayFormStuck: "We konden het betaalformulier niet laden. Controleer je verbinding en probeer het opnieuw.",
    ckRetry: "Opnieuw proberen",
    ckAddToOrder: "+ Toevoegen aan mijn bestelling",
    ckAdded: "✓ Toegevoegd",
    ckBumpsTitle: "TOEVOEGEN AAN JE BESTELLING",
    ckExpires: (t) => `Aanbod verloopt over ${t}`,
    ckSummary: "Overzicht van je bestelling",
    ckIncludesFree: "GRATIS INBEGREPEN",
    ckFree: "GRATIS",
    ckTotal: "Totaal",
    ckVat: (p) => `Btw (${p}%)`,
    ckSave: (x) => `Je bespaart ${x}`,
    ckSecurePay: "Veilige betaling",
    ckSoldBy: "Verkocht door",
    ckTerms: "Algemene voorwaarden",
    ckPrivacy: "Privacybeleid",
    ckRefunds: "Terugbetalingen",
    ckStatement: (n) => `Op je afschrift staat dit als ${n}.`,
    ckOrPayOther: "of betaal op een andere manier",
    ckSupport: "Klantenservice",
    ckAmountsIn: (c) => `Bedragen in ${c}.`,
    ckSecureProcessed: "Betaling veilig verwerkt.",
  },
  da: {
    thanksTitle: "Tak!",
    thanksTitleNamed: "Tak",
    ready: "er klar.",
    alsoSent: "Vi har også sendt det til",
    download: "Download",
    included: "Inkluderet i din ordre:",
    emailHelp:
      "Ingen mail? Tjek dit spamfilter. Linket ovenfor virker under alle omstændigheder.",
    processing: "Din betaling behandles",
    processingBody:
      "Nogle metoder tager op til 24 timer. Så snart betalingen er gået igennem, sender vi adgangen på mail.",
    notFound: "Vi kunne ikke finde din ordre",
    missingId: "Ordrenummer mangler",
    guarantee: (d) => `${d} dages garanti`,
    upsellKicker: "Kun for kunder, der lige har købt",
    upsellAdd: "Ja, læg det i min ordre",
    upsellNo: "Nej tak",
    upsellOneClick:
      "Ét klik: vi bruger det kort, du lige har brugt. Du skal ikke indtaste noget igen.",
    upsellAdded: "Lagt i din ordre",
    continueToDownloads: "Gå til dine downloads",
    upsellFailed: "Vi kunne ikke trække beløbet på dit kort. Din ordre står stadig.",
    mailSubject: (s) => `Din download fra ${s} er klar`,
    mpAviso: "Du betaler hos Mercado Pago — kort, i rater eller kontant. Derefter kommer du tilbage hertil.",
    dlBadLink: "Ugyldigt link",
    dlNotFound: "Ordren blev ikke fundet",
    dlCheckLink: "Tjek linket i din mail.",
    dlRefunded: "Denne ordre er refunderet.",
    dlPending: (s) => `Betalingen er ikke gået igennem endnu. Har du allerede betalt, så skriv til os på ${s}.`,
    dlNotInOrder: (s) => `Dette produkt er ikke en del af ordren. Skriv til os på ${s}.`,
    mailHi: (n) => (n ? `Hej ${n},` : "Hej,"),
    mailReady: (s) => `Dit materiale fra <strong>${s}</strong> er klar.`,
    mailOpen: (p) => `Åbn ${p}`,
    mailIncluded: "Inkluderet i din ordre:",
    mailFallback: "Virker knappen ikke, så kopier dette link:",
    mailGuarantee: (d) =>
      `${d} dages garanti ved reelle problemer med produktet: svar på denne mail og fortæl, hvad der skete.`,
    mailOrder: "Ordre",
    mailSupport: "Brug for hjælp? Svar blot på denne mail.",
    mailPreheader: (p) => `${p} er klar: åbn den herfra med ét klik.`,
    mailHeadline: "Dit materiale er klar",
    mailThanks: (n, s) => `${n ? `Hej ${n}, tak` : "Tak"} for dit køb hos ${s}.`,
    mailYourOrder: "Din ordre",
    mailDownload: "Download",
    mailInside: "I mappen",
    presaleNote: (d) => `Forudbestilling · leveres på mail inden ${PLAZO.da(d)}`,
    presaleBadge: (d) => `Kommer inden ${PLAZO.da(d)}`,
    mailPresaleTitle: `Din bog er på vej`,
    mailPresaleBody: (d) => `Dit eksemplar er til sidste gennemgang før udgivelse. Den kommer på mail inden ${PLAZO.da(d)}, til denne samme adresse — du skal ikke gøre noget.`,
    mailSubjectPresale: (s) => `Din ordre hos ${s} er bekræftet`,
    mailPreheaderPresale: (p, d) => `${p} er på vej — inden ${PLAZO.da(d)}.`,
    mailHeadlinePresale: `Din ordre er bekræftet`,
    mailPaid: "Betalt i alt",
    mailGuaranteeTitle: (d) => `${d} dages garanti`,
    mailGuaranteeBody: "Er der reelt noget galt (en fil kan ikke åbnes, eller indholdet er ikke det, vi beskriver), så svar på denne mail og fortæl, hvad der skete: vi retter det eller giver dig pengene tilbage. Det er en digital PDF, og der sendes ikke noget fysisk, så at forvente en trykt bog eller at skifte mening efter download er ikke grund til refusion.",
    mailTip: "Tip: gem mappen på dit Google Drev, så har du den altid, også offline.",
    recSubject: (p) => `Du efterlod ${p} i din kurv`,
    recPreheader: "Din ordre ligger der stadig, til samme pris.",
    recHeadline: "Har du glemt noget?",
    recBody: (p) => `Du begyndte at købe ${p}, men blev ikke færdig. Vi har gemt den til dig, til samme pris.`,
    recCta: "Gennemfør dit køb",
    recFoot: "Gik der noget galt med betalingen, så svar på denne mail, og vi hjælper dig.",
    ckSecure: "Sikker checkout",
    ckBuying: (n) => `${n} ${n === 1 ? "person køber" : "personer køber"} lige nu`,
    ckPersonal: "Dine oplysninger",
    ckEmail: "E-mail",
    ckEmailHelp: "Her får du dit materiale lige efter købet",
    ckFirstName: "Fornavn",
    ckLastName: "Efternavn",
    ckPhone: "Telefon",
    ckPayMethod: "Betalingsmetode",
    ckPay: (t) => `Betal ${t}`,
    ckProcessing: "Behandler…",
    ckAuthRequired: "Din bank vil have dig til at bekræfte betalingen. Tryk Betal igen og godkend i din bankapp, eller brug et andet kort.",
    ckPayNotDone: "Din betaling blev ikke gennemført. Prøv igen, eller vælg en anden betalingsmetode.",
    ckPayFormStuck: "Vi kunne ikke indlæse betalingsformularen. Tjek din forbindelse og prøv igen.",
    ckRetry: "Prøv igen",
    ckAddToOrder: "+ Læg i min ordre",
    ckAdded: "✓ Tilføjet",
    ckBumpsTitle: "LÆG TIL DIN ORDRE",
    ckExpires: (t) => `Tilbuddet udløber om ${t}`,
    ckSummary: "Ordreoversigt",
    ckIncludesFree: "GRATIS MED",
    ckFree: "GRATIS",
    ckTotal: "I alt",
    ckVat: (p) => `Moms (${p}%)`,
    ckSave: (x) => `Du sparer ${x}`,
    ckSecurePay: "Sikker betaling",
    ckSoldBy: "Sælges af",
    ckTerms: "Handelsbetingelser",
    ckPrivacy: "Privatlivspolitik",
    ckRefunds: "Refusion",
    ckStatement: (n) => `På din kontoudskrift står det som ${n}.`,
    ckOrPayOther: "eller betal på en anden måde",
    ckSupport: "Support",
    ckAmountsIn: (c) => `Beløb i ${c}.`,
    ckSecureProcessed: "Betalingen behandles sikkert.",
  },
  sv: {
    thanksTitle: "Tack!",
    thanksTitleNamed: "Tack",
    ready: "finns nu att ladda ner.",
    alsoSent: "Vi har också skickat det till",
    download: "Ladda ner",
    included: "Ingår i din beställning:",
    emailHelp:
      "Har mejlet inte kommit? Kolla skräpposten. Länken ovan fungerar oavsett.",
    processing: "Din betalning behandlas",
    processingBody:
      "Vissa betalsätt tar upp till 24 timmar. Så fort betalningen går igenom skickar vi åtkomsten med e-post.",
    notFound: "Vi kunde inte hitta din beställning",
    missingId: "Ordernummer saknas",
    guarantee: (d) => `${d} dagars garanti`,
    upsellKicker: "Bara för dig som just har handlat",
    upsellAdd: "Ja, lägg till i min beställning",
    upsellNo: "Nej tack",
    upsellOneClick:
      "Ett klick: vi använder kortet du just betalade med. Du behöver inte fylla i något igen.",
    upsellAdded: "Tillagd i din beställning",
    continueToDownloads: "Till dina nedladdningar",
    upsellFailed: "Vi kunde inte dra beloppet från ditt kort. Din beställning gäller ändå.",
    mailSubject: (s) => `Din nedladdning från ${s} är klar`,
    mpAviso: "Du betalar hos Mercado Pago — med kort, delbetalning eller kontant. Sedan kommer du tillbaka hit.",
    dlBadLink: "Ogiltig länk",
    dlNotFound: "Beställningen hittades inte",
    dlCheckLink: "Kontrollera länken i mejlet.",
    dlRefunded: "Den här beställningen är återbetald.",
    dlPending: (s) => `Betalningen har inte gått igenom ännu. Har du redan betalat, skriv till oss på ${s}.`,
    dlNotInOrder: (s) => `Den här produkten ingår inte i beställningen. Skriv till oss på ${s}.`,
    mailHi: (n) => (n ? `Hej ${n},` : "Hej,"),
    mailReady: (s) => `Ditt material från <strong>${s}</strong> är klart.`,
    mailOpen: (p) => `Öppna ${p}`,
    mailIncluded: "Ingår i din beställning:",
    mailFallback: "Fungerar inte knappen? Kopiera den här länken:",
    mailGuarantee: (d) =>
      `${d} dagars garanti vid verkliga problem med produkten: svara på det här mejlet och berätta vad som hände.`,
    mailOrder: "Beställning",
    mailSupport: "Behöver du hjälp? Svara bara på det här mejlet.",
    mailPreheader: (p) => `${p} är klar: öppna den härifrån med ett klick.`,
    mailHeadline: "Ditt material är klart",
    mailThanks: (n, s) => `${n ? `Hej ${n}, tack` : "Tack"} för ditt köp hos ${s}.`,
    mailYourOrder: "Din beställning",
    mailDownload: "Ladda ner",
    mailInside: "I mappen",
    presaleNote: (d) => `Förbeställning · kommer till din e-post inom ${PLAZO.sv(d)}`,
    presaleBadge: (d) => `Kommer inom ${PLAZO.sv(d)}`,
    mailPresaleTitle: `Din bok är på väg`,
    mailPresaleBody: (d) => `Ditt exemplar är i den sista genomgången före release. Den kommer med e-post inom ${PLAZO.sv(d)}, till den här samma adressen — du behöver inte göra något.`,
    mailSubjectPresale: (s) => `Din beställning hos ${s} är bekräftad`,
    mailPreheaderPresale: (p, d) => `${p} är på väg — inom ${PLAZO.sv(d)}.`,
    mailHeadlinePresale: `Din beställning är bekräftad`,
    mailPaid: "Totalt betalt",
    mailGuaranteeTitle: (d) => `${d} dagars garanti`,
    mailGuaranteeBody: "Är något verkligen fel (en fil går inte att öppna, eller innehållet är inte det vi beskriver), svara på det här mejlet och berätta vad som hände: vi löser det eller betalar tillbaka. Det är en digital PDF och ingenting skickas fysiskt, så att vänta sig en tryckt bok eller att ändra sig efter nedladdningen är inte skäl för återbetalning.",
    mailTip: "Tips: spara mappen på din Google Drive, då har du den alltid med dig, även offline.",
    recSubject: (p) => `Du lämnade ${p} i varukorgen`,
    recPreheader: "Din beställning ligger kvar, till samma pris.",
    recHeadline: "Har du glömt något?",
    recBody: (p) => `Du började köpa ${p} men blev inte klar. Vi har sparat den till dig, till samma pris.`,
    recCta: "Slutför ditt köp",
    recFoot: "Gick något fel med betalningen? Svara på det här mejlet och vi hjälper dig.",
    ckSecure: "Säker kassa",
    ckBuying: (n) => `${n} ${n === 1 ? "person köper" : "personer köper"} just nu`,
    ckPersonal: "Dina uppgifter",
    ckEmail: "E-post",
    ckEmailHelp: "Hit skickar vi materialet direkt efter köpet",
    ckFirstName: "Förnamn",
    ckLastName: "Efternamn",
    ckPhone: "Telefon",
    ckPayMethod: "Betalsätt",
    ckPay: (t) => `Betala ${t}`,
    ckProcessing: "Behandlar…",
    ckAuthRequired: "Din bank vill att du bekräftar betalningen. Tryck på «Betala» igen och godkänn kontrollen i din bankapp, eller använd ett annat kort.",
    ckPayNotDone: "Betalningen slutfördes inte. Försök igen eller välj ett annat betalsätt.",
    ckPayFormStuck: "Vi kunde inte läsa in betalformuläret. Kontrollera din anslutning och försök igen.",
    ckRetry: "Försök igen",
    ckAddToOrder: "+ Lägg till i min beställning",
    ckAdded: "✓ Tillagd",
    ckBumpsTitle: "LÄGG TILL I DIN BESTÄLLNING",
    ckExpires: (t) => `Erbjudandet går ut om ${t}`,
    ckSummary: "Ordersammanfattning",
    ckIncludesFree: "INGÅR GRATIS",
    ckFree: "GRATIS",
    ckTotal: "Totalt",
    ckVat: (p) => `Moms (${p} %)`,
    ckSave: (x) => `Du sparar ${x}`,
    ckSecurePay: "Säker betalning",
    ckSoldBy: "Säljs av",
    ckTerms: "Köpvillkor",
    ckPrivacy: "Integritetspolicy",
    ckRefunds: "Återbetalning",
    ckStatement: (n) => `På ditt kontoutdrag står köpet som ${n}.`,
    ckOrPayOther: "eller betala på annat sätt",
    ckSupport: "Kundtjänst",
    ckAmountsIn: (c) => `Belopp i ${c}.`,
    ckSecureProcessed: "Betalningen hanteras säkert.",
  },
  cs: {
    thanksTitle: "Děkujeme!",
    thanksTitleNamed: "Děkujeme",
    // Sin adjetivo a proposito: el nombre del producto es extranjero y en checo
    // el adjetivo tendria que concordar en genero («je připravený/á/é»).
    ready: "je k dispozici.",
    alsoSent: "Poslali jsme to také na",
    download: "Stáhnout",
    included: "Součást vaší objednávky:",
    emailHelp:
      "E-mail nepřišel? Podívejte se do spamu. Odkaz výše funguje i tak.",
    processing: "Vaše platba se zpracovává",
    processingBody:
      "Některé platební metody trvají až 24 hodin. Jakmile platba projde, pošleme vám přístup e-mailem.",
    notFound: "Vaši objednávku jsme nenašli",
    missingId: "Chybí identifikátor objednávky",
    guarantee: (d) => `Garance ${d} dní`,
    upsellKicker: "Pouze pro zákazníky, kteří právě nakoupili",
    upsellAdd: "Ano, přidat k objednávce",
    upsellNo: "Ne, děkuji",
    upsellOneClick:
      "Jedno kliknutí: použijeme kartu, kterou jste právě zaplatili. Nic nemusíte zadávat znovu.",
    upsellAdded: "Přidáno k vaší objednávce",
    continueToDownloads: "Přejít ke stažení",
    upsellFailed: "Platbu z karty se nám nepodařilo provést. Vaše objednávka přesto platí.",
    mailSubject: (s) => `Váš materiál z ${s} je připraven ke stažení`,
    mpAviso: "Zaplatíte na Mercado Pago — kartou, na splátky nebo v hotovosti. Pak se vrátíte sem.",
    dlBadLink: "Neplatný odkaz",
    dlNotFound: "Objednávka nenalezena",
    dlCheckLink: "Zkontrolujte odkaz v e-mailu.",
    dlRefunded: "U této objednávky jsme peníze vrátili.",
    dlPending: (s) => `Platba zatím nebyla připsána. Pokud jste už zaplatili, napište nám na ${s}.`,
    dlNotInOrder: (s) => `Tento produkt není součástí objednávky. Napište nám na ${s}.`,
    mailHi: (n) => (n ? `Dobrý den, ${n},` : "Dobrý den,"),
    mailReady: (s) => `Váš materiál z <strong>${s}</strong> je připraven.`,
    mailOpen: (p) => `Otevřít ${p}`,
    mailIncluded: "Součást vaší objednávky:",
    mailFallback: "Pokud tlačítko nefunguje, zkopírujte tento odkaz:",
    mailGuarantee: (d) =>
      `Garance ${d} dní na skutečné problémy s produktem: odpovězte na tento e-mail a napište nám, co se stalo.`,
    mailOrder: "Objednávka",
    mailSupport: "Potřebujete pomoc? Stačí odpovědět na tento e-mail.",
    mailPreheader: (p) => `${p} je připraven: otevřete jej odsud jedním kliknutím.`,
    mailHeadline: "Váš materiál je připraven",
    mailThanks: (n, s) => `${n ? `Dobrý den, ${n}, děkujeme` : "Děkujeme"} za váš nákup u ${s}.`,
    mailYourOrder: "Vaše objednávka",
    mailDownload: "Stáhnout",
    mailInside: "Ve složce",
    presaleNote: (d) => `Předprodej · doručíme e-mailem do ${PLAZO.cs(d)}`,
    presaleBadge: (d) => `Doručíme do ${PLAZO.cs(d)}`,
    mailPresaleTitle: `Vaše kniha je na cestě`,
    mailPresaleBody: (d) => `Vaše kopie prochází poslední kontrolou před vydáním. Přijde e-mailem do ${PLAZO.cs(d)} na tuto stejnou adresu — nemusíte nic dělat.`,
    mailSubjectPresale: (s) => `Vaše objednávka u ${s} je potvrzena`,
    mailPreheaderPresale: (p, d) => `${p} je na cestě — do ${PLAZO.cs(d)}.`,
    mailHeadlinePresale: `Vaše objednávka je potvrzena`,
    mailPaid: "Zaplaceno celkem",
    mailGuaranteeTitle: (d) => `Garance ${d} dní`,
    mailGuaranteeBody: "Pokud je něco skutečně v nepořádku (soubor se neotevře nebo obsah neodpovídá popisu), odpovězte na tento e-mail a napište nám, co se stalo: vyřešíme to, nebo vám vrátíme peníze. Jde o digitální PDF a nic neposíláme poštou, takže očekávání tištěné knihy ani změna rozhodnutí po stažení nejsou důvodem k vrácení peněz.",
    mailTip: "Tip: uložte si složku na Google Disk, abyste ji měli vždy po ruce, i bez připojení.",
    recSubject: (p) => `Nechali jste ${p} v košíku`,
    recPreheader: "Vaše objednávka tam stále je, za stejnou cenu.",
    recHeadline: "Zapomněli jste na něco?",
    recBody: (p) => `Začali jste kupovat ${p}, ale nákup jste nedokončili. Uložili jsme vám jej za stejnou cenu.`,
    recCta: "Dokončit nákup",
    recFoot: "Pokud se při platbě něco pokazilo, odpovězte na tento e-mail a pomůžeme vám.",
    ckSecure: "Bezpečný nákup",
    // Checo: 1 → «člověk», 2-4 → «lidé», 5+ → genitivo «lidí» con el verbo en singular.
    ckBuying: (n) => (n === 1 ? "Právě si to kupuje 1 člověk" : n < 5 ? `Právě si to kupují ${n} lidé` : `Právě si to kupuje ${n} lidí`),
    ckPersonal: "Vaše údaje",
    ckEmail: "E-mail",
    ckEmailHelp: "Sem vám materiál pošleme hned po nákupu",
    ckFirstName: "Jméno",
    ckLastName: "Příjmení",
    ckPhone: "Telefon",
    ckPayMethod: "Způsob platby",
    ckPay: (t) => `Zaplatit ${t}`,
    ckProcessing: "Zpracování…",
    ckAuthRequired: "Vaše banka vyžaduje potvrzení platby. Klepněte znovu na «Zaplatit» a potvrďte ověření v aplikaci banky, nebo použijte jinou kartu.",
    ckPayNotDone: "Platba nebyla dokončena. Zkuste to znovu nebo zvolte jiný způsob platby.",
    ckPayFormStuck: "Platební formulář se nepodařilo načíst. Zkontrolujte připojení a zkuste to znovu.",
    ckRetry: "Zkusit znovu",
    ckAddToOrder: "+ Přidat k objednávce",
    ckAdded: "✓ Přidáno",
    ckBumpsTitle: "PŘIDEJTE K OBJEDNÁVCE",
    ckExpires: (t) => `Nabídka končí za ${t}`,
    ckSummary: "Přehled objednávky",
    ckIncludesFree: "OBSAHUJE ZDARMA",
    ckFree: "ZDARMA",
    ckTotal: "Celkem",
    ckVat: (p) => `DPH (${p} %)`,
    ckSave: (x) => `Ušetříte ${x}`,
    ckSecurePay: "Bezpečná platba",
    ckSoldBy: "Prodejce",
    ckTerms: "Obchodní podmínky",
    ckPrivacy: "Zásady ochrany osobních údajů",
    ckRefunds: "Vrácení peněz",
    ckStatement: (n) => `Na výpisu z karty se platba zobrazí jako ${n}.`,
    ckOrPayOther: "nebo zaplaťte jinak",
    ckSupport: "Podpora",
    ckAmountsIn: (c) => `Ceny v ${c}.`,
    ckSecureProcessed: "Platba je zpracována bezpečně.",
  },
  es: {
    thanksTitle: "¡Gracias!",
    thanksTitleNamed: "Gracias",
    ready: "ya está listo.",
    alsoSent: "También te lo hemos enviado a",
    download: "Descargar",
    included: "Incluido en tu pedido:",
    emailHelp:
      "¿No te ha llegado el email? Mira en spam. El enlace de arriba funciona igual.",
    processing: "Estamos procesando tu pago",
    processingBody:
      "Algunos métodos tardan hasta 24 horas. En cuanto se acredite, te enviamos el acceso por email.",
    notFound: "No encontramos tu pedido",
    missingId: "Falta el identificador de la compra",
    guarantee: (d) => `Garantía de ${d} días`,
    upsellKicker: "Oferta reservada para quien acaba de comprar",
    upsellAdd: "Sí, añádelo a mi pedido",
    upsellNo: "No, gracias",
    upsellOneClick:
      "Un clic: usamos la misma tarjeta. No tienes que introducir nada de nuevo.",
    upsellAdded: "Añadido a tu pedido",
    continueToDownloads: "Ir a mis descargas",
    upsellFailed: "No pudimos cobrar la tarjeta. Tu pedido igual está confirmado.",
    mailSubject: (s) => `Tu descarga de ${s} ya está lista`,
    mpAviso: "Vas a pagar en Mercado Pago: tarjeta, cuotas o efectivo. Después volvés acá.",
    dlBadLink: "Enlace no válido",
    dlNotFound: "Pedido no encontrado",
    dlCheckLink: "Revisa el enlace del correo.",
    dlRefunded: "Este pedido fue reembolsado.",
    dlPending: (s) => `El pago todavía no está acreditado. Si ya pagaste, escríbenos a ${s}.`,
    dlNotInOrder: (s) => `Este producto no es parte del pedido. Escríbenos a ${s}.`,
    mailHi: (n) => (n ? `Hola ${n},` : "Hola,"),
    mailReady: (s) => `Tu material de <strong>${s}</strong> ya está listo.`,
    mailOpen: (p) => `Abrir ${p}`,
    mailIncluded: "Incluido en tu pedido:",
    mailFallback: "Si el botón no funciona, copia este enlace:",
    mailGuarantee: (d) =>
      `Garantía de ${d} días por problemas reales con el producto: responde a este email y cuéntanos qué ha pasado.`,
    mailOrder: "Pedido",
    mailSupport: "¿Necesitas ayuda? Responde a este email.",
    mailPreheader: (p) => `${p} ya está listo: ábrelo desde aquí en un clic.`,
    mailHeadline: "Tu material ya está listo",
    mailThanks: (n, s) => `${n ? `Hola ${n}, gracias` : "Gracias"} por tu compra en ${s}.`,
    mailYourOrder: "Tu pedido",
    mailDownload: "Descargar",
    mailInside: "Dentro de la carpeta",
    presaleNote: (d) => `📦 Preventa · te llega por email en ${PLAZO.es(d)}`,
    presaleBadge: (d) => `Llega en ${PLAZO.es(d)}`,
    mailPresaleTitle: `Tu libro está en camino`,
    mailPresaleBody: (d) => `Tu copia está en la revisión final antes de publicarse. Te llega por email en ${PLAZO.es(d)}, a esta misma dirección: no hay nada que hacer.`,
    mailSubjectPresale: (s) => `Tu pedido en ${s} está confirmado`,
    mailPreheaderPresale: (p, d) => `${p} está en camino: en ${PLAZO.es(d)}.`,
    mailHeadlinePresale: `Tu pedido está confirmado`,
    mailPaid: "Total pagado",
    mailGuaranteeTitle: (d) => `Garantía de ${d} días`,
    mailGuaranteeBody: "Si hay un problema real (un archivo que no abre o un contenido distinto al que describimos), responde a este email y cuéntanos qué ha pasado: lo solucionamos o te devolvemos el dinero. Es un PDF digital y no se envía nada físico: esperar un libro impreso o arrepentirse después de descargarlo no son motivo de reembolso.",
    mailTip: "Consejo: guarda la carpeta en tu Google Drive para tenerla siempre, incluso sin conexión.",
    recSubject: (p) => `Te has dejado ${p} en el carrito`,
    recPreheader: "Tu pedido sigue ahí, al mismo precio.",
    recHeadline: "¿Se te ha olvidado algo?",
    recBody: (p) => `Empezaste a comprar ${p} pero no terminaste. Te lo guardamos al mismo precio.`,
    recCta: "Terminar la compra",
    recFoot: "Si has tenido un problema con el pago, responde a este email y te ayudamos.",
    ckSecure: "Checkout seguro",
    ckBuying: (n) => `${n} ${n === 1 ? "persona está comprando" : "personas están comprando"} ahora mismo`,
    ckPersonal: "Datos personales",
    ckEmail: "Correo electrónico",
    ckEmailHelp: "Aquí recibirás tu producto inmediatamente después de la compra",
    ckFirstName: "Nombre",
    ckLastName: "Apellidos",
    ckPhone: "Teléfono",
    ckPayMethod: "Método de pago",
    ckPay: (t) => `Pagar ${t}`,
    ckProcessing: "Procesando…",
    ckAuthRequired: "Tu banco pide que confirmes el pago. Pulsa de nuevo «Pagar» y aprueba la verificación en la app de tu banco, o usa otra tarjeta.",
    ckPayNotDone: "El pago no se completó. Inténtalo de nuevo o elige otro método de pago.",
    ckPayFormStuck: "No pudimos cargar el formulario de pago. Revisá la conexión y probá de nuevo.",
    ckRetry: "Reintentar",
    ckAddToOrder: "+ Añadir a mi pedido",
    ckAdded: "✓ Añadido",
    ckBumpsTitle: "AÑADE A TU PEDIDO",
    ckExpires: (t) => `La oferta expira en ${t}`,
    ckSummary: "Resumen del pedido",
    ckIncludesFree: "INCLUYE GRATIS",
    ckFree: "GRATIS",
    ckTotal: "Precio total",
    ckVat: (p) => `IVA (${p}%)`,
    ckSave: (x) => `Ahorras ${x}`,
    ckSecurePay: "Pago seguro",
    ckSoldBy: "Vendido por",
    ckTerms: "Términos y condiciones",
    ckPrivacy: "Política de privacidad",
    ckRefunds: "Reembolsos",
    ckStatement: (n) => `En el extracto de tu tarjeta aparecerá como ${n}.`,
    ckOrPayOther: "o paga de otra forma",
    ckSupport: "Soporte",
    ckAmountsIn: (c) => `Importes en ${c}.`,
    ckSecureProcessed: "Pago procesado de forma segura.",
  },
  "pt-BR": {
    thanksTitle: "Obrigado!",
    thanksTitleNamed: "Obrigado",
    ready: "está pronto.",
    alsoSent: "Também enviamos para",
    download: "Baixar",
    included: "Incluído no seu pedido:",
    emailHelp:
      "Não achou o email? Confira o spam. O link acima funciona de qualquer forma.",
    processing: "Seu pagamento está sendo processado",
    processingBody:
      "Alguns métodos levam até 24 horas. Assim que cair, enviamos o acesso por email.",
    notFound: "Não encontramos seu pedido",
    missingId: "Falta o identificador da compra",
    guarantee: (d) => `Garantia de ${d} dias`,
    upsellKicker: "Oferta reservada para quem acabou de comprar",
    upsellAdd: "Sim, quero adicionar",
    upsellNo: "Não, obrigado",
    upsellOneClick:
      "Um clique: usamos o mesmo cartão. Nada para digitar de novo.",
    upsellAdded: "Adicionado ao seu pedido",
    continueToDownloads: "Ir para meus downloads",
    upsellFailed: "Não conseguimos cobrar o cartão. Seu pedido continua confirmado.",
    mailSubject: (s) => `Seu download da ${s} está pronto`,
    mpAviso: "Você vai pagar no Mercado Pago: cartão, parcelas ou dinheiro. Depois volta pra cá.",
    dlBadLink: "Link inválido",
    dlNotFound: "Pedido não encontrado",
    dlCheckLink: "Confere o link do e-mail.",
    dlRefunded: "Este pedido foi reembolsado.",
    dlPending: (s) => `O pagamento ainda não foi aprovado. Se você já pagou, escreve para ${s}.`,
    dlNotInOrder: (s) => `Este produto não faz parte do pedido. Escreve para ${s}.`,
    mailHi: (n) => (n ? `Olá ${n},` : "Olá,"),
    mailReady: (s) => `Seu material da <strong>${s}</strong> está pronto.`,
    mailOpen: (p) => `Abrir ${p}`,
    mailIncluded: "Incluído no seu pedido:",
    mailFallback: "Se o botão não funcionar, copie este link:",
    mailGuarantee: (d) =>
      `Garantia de ${d} dias para problemas reais com o produto: responda este email e conte o que aconteceu.`,
    mailOrder: "Pedido",
    mailSupport: "Precisa de ajuda? Responda este email.",
    mailPreheader: (p) => `${p} está pronto: abra daqui em um clique.`,
    mailHeadline: "Seu material está pronto",
    mailThanks: (n, s) => `${n ? `Olá ${n}, obrigado` : "Obrigado"} pela sua compra na ${s}.`,
    mailYourOrder: "Seu pedido",
    mailDownload: "Baixar",
    mailInside: "Dentro da pasta",
    presaleNote: (d) => `📦 Pré-venda · chega no seu e-mail em até ${PLAZO["pt-BR"](d)}`,
    presaleBadge: (d) => `Chega em até ${PLAZO["pt-BR"](d)}`,
    mailPresaleTitle: `Seu livro está a caminho`,
    mailPresaleBody: (d) => `Sua cópia está na revisão final antes do lançamento. Chega por e-mail em até ${PLAZO["pt-BR"](d)}, neste mesmo endereço: você não precisa fazer nada.`,
    mailSubjectPresale: (s) => `Seu pedido na ${s} está confirmado`,
    mailPreheaderPresale: (p, d) => `${p} está a caminho: em até ${PLAZO["pt-BR"](d)}.`,
    mailHeadlinePresale: `Seu pedido está confirmado`,
    mailPaid: "Total pago",
    mailGuaranteeTitle: (d) => `Garantia de ${d} dias`,
    mailGuaranteeBody: "Se houver um problema real (um arquivo que não abre ou um conteúdo diferente do descrito), responda este email e conte o que aconteceu: resolvemos ou devolvemos seu dinheiro. É um PDF digital e nada é enviado: esperar um livro impresso ou mudar de ideia depois do download não dão direito a reembolso.",
    mailTip: "Dica: salve a pasta no seu Google Drive para ter sempre com você, mesmo offline.",
    recSubject: (p) => `Você deixou ${p} no carrinho`,
    recPreheader: "Seu pedido continua lá, pelo mesmo preço.",
    recHeadline: "Esqueceu alguma coisa?",
    recBody: (p) => `Você começou a comprar ${p} mas não terminou. Guardamos para você, pelo mesmo preço.`,
    recCta: "Finalizar a compra",
    recFoot: "Se teve algum problema com o pagamento, responda este email e ajudamos você.",
    ckSecure: "Checkout seguro",
    ckBuying: (n) => `${n} ${n === 1 ? "pessoa está comprando" : "pessoas estão comprando"} agora`,
    ckPersonal: "Seus dados",
    ckEmail: "Email",
    ckEmailHelp: "Você recebe o material aqui logo após a compra",
    ckFirstName: "Nome",
    ckLastName: "Sobrenome",
    ckPhone: "Telefone",
    ckPayMethod: "Forma de pagamento",
    ckPay: (t) => `Pagar ${t}`,
    ckProcessing: "Processando…",
    ckAuthRequired: "Seu banco pede para confirmar o pagamento. Toque de novo em Pagar e aprove a verificação no app do banco, ou use outro cartão.",
    ckPayNotDone: "O pagamento não foi concluído. Tente novamente ou escolha outra forma de pagamento.",
    ckPayFormStuck: "Não conseguimos carregar o formulário de pagamento. Verifique a conexão e tente de novo.",
    ckRetry: "Tentar de novo",
    ckAddToOrder: "+ Adicionar ao pedido",
    ckAdded: "✓ Adicionado",
    ckBumpsTitle: "ADICIONE AO SEU PEDIDO",
    ckExpires: (t) => `A oferta expira em ${t}`,
    ckSummary: "Resumo do pedido",
    ckIncludesFree: "INCLUI GRÁTIS",
    ckFree: "GRÁTIS",
    ckTotal: "Total",
    ckVat: (p) => `IVA (${p}%)`,
    ckSave: (x) => `Você economiza ${x}`,
    ckSecurePay: "Pagamento seguro",
    ckSoldBy: "Vendido por",
    ckTerms: "Termos e condições",
    ckPrivacy: "Política de privacidade",
    ckRefunds: "Reembolsos",
    ckStatement: (n) => `Na fatura aparece como ${n}.`,
    ckOrPayOther: "ou pague de outra forma",
    ckSupport: "Suporte",
    ckAmountsIn: (c) => `Valores em ${c}.`,
    ckSecureProcessed: "Pagamento processado com segurança.",
  },
  fr: {
    thanksTitle: "Merci !",
    thanksTitleNamed: "Merci",
    ready: "est prêt.",
    alsoSent: "Nous l'avons aussi envoyé à",
    download: "Télécharger",
    included: "Inclus dans ta commande :",
    emailHelp: "Tu ne trouves pas l'e-mail ? Regarde dans les spams. Le lien ci-dessus fonctionne de toute façon.",
    processing: "Ton paiement est en cours de traitement",
    processingBody: "Certains moyens de paiement prennent jusqu'à 24 heures. Dès qu'il est validé, nous t'envoyons l'accès par e-mail.",
    notFound: "Nous ne trouvons pas ta commande",
    missingId: "Identifiant d'achat manquant",
    guarantee: (d) => `Garantie de ${d} jours`,
    upsellKicker: "Offre réservée à ceux qui viennent d'acheter",
    upsellAdd: "Oui, ajoute-le à ma commande",
    upsellNo: "Non, merci",
    upsellOneClick: "Un clic : nous utilisons la carte que tu viens d'utiliser. Rien à ressaisir.",
    upsellAdded: "Ajouté à ta commande",
    continueToDownloads: "Aller à mes téléchargements",
    upsellFailed: "Nous n'avons pas pu débiter ta carte. Ta commande reste confirmée.",
    mailSubject: (s) => `Ton téléchargement ${s} est prêt`,
    mpAviso: "Tu paieras sur Mercado Pago : carte, paiement en plusieurs fois ou espèces. Puis tu reviens ici.",
    dlBadLink: "Lien invalide",
    dlNotFound: "Commande introuvable",
    dlCheckLink: "Vérifie le lien de l’e-mail.",
    dlRefunded: "Cette commande a été remboursée.",
    dlPending: (s) => `Le paiement n’est pas encore validé. Si tu as déjà payé, écris-nous à ${s}.`,
    dlNotInOrder: (s) => `Ce produit ne fait pas partie de la commande. Écris-nous à ${s}.`,
    mailHi: (n) => (n ? `Bonjour ${n},` : "Bonjour,"),
    mailReady: (s) => `Ton contenu <strong>${s}</strong> est prêt.`,
    mailOpen: (p) => `Ouvrir ${p}`,
    mailIncluded: "Inclus dans ta commande :",
    mailFallback: "Si le bouton ne fonctionne pas, copie ce lien :",
    mailGuarantee: (d) =>
      `Garantie de ${d} jours pour les vrais problèmes liés au produit : réponds à cet e-mail et raconte-nous ce qui s'est passé.`,
    mailOrder: "Commande",
    mailSupport: "Besoin d'aide ? Réponds à cet e-mail.",
    mailPreheader: (p) => `${p} est prêt : ouvre-le d'ici en un clic.`,
    mailHeadline: "Ton contenu est prêt",
    mailThanks: (n, s) => `${n ? `Bonjour ${n}, merci` : "Merci"} pour ton achat sur ${s}.`,
    mailYourOrder: "Ta commande",
    mailDownload: "Télécharger",
    mailInside: "Dans le dossier",
    presaleNote: (d) => `📦 Prévente · tu le reçois par e-mail sous ${PLAZO.fr(d)}`,
    presaleBadge: (d) => `Arrive sous ${PLAZO.fr(d)}`,
    mailPresaleTitle: `Ton livre arrive`,
    mailPresaleBody: (d) => `Ton exemplaire est en relecture finale avant publication. Il arrive par e-mail sous ${PLAZO.fr(d)}, à cette même adresse : tu n'as rien à faire.`,
    mailSubjectPresale: (s) => `Ta commande chez ${s} est confirmée`,
    mailPreheaderPresale: (p, d) => `${p} arrive : sous ${PLAZO.fr(d)}.`,
    mailHeadlinePresale: `Ta commande est confirmée`,
    mailPaid: "Total payé",
    mailGuaranteeTitle: (d) => `Garantie de ${d} jours`,
    mailGuaranteeBody: "S'il y a un vrai problème (un fichier qui ne s'ouvre pas ou un contenu différent de celui décrit), réponds à cet e-mail et raconte-nous ce qui s'est passé : on le règle ou on te rembourse. C'est un PDF numérique et rien n'est expédié : attendre un livre imprimé ou changer d'avis après le téléchargement ne donnent pas droit à un remboursement.",
    mailTip: "Astuce : enregistre le dossier dans ton Google Drive pour l'avoir toujours avec toi, même hors ligne.",
    recSubject: (p) => `Tu as laissé ${p} dans ton panier`,
    recPreheader: "Ta commande t'attend toujours, au même prix.",
    recHeadline: "Tu as oublié quelque chose ?",
    recBody: (p) => `Tu as commencé l'achat de ${p} sans le terminer. Nous l'avons gardé pour toi, au même prix.`,
    recCta: "Terminer mon achat",
    recFoot: "Si tu as eu un problème avec le paiement, réponds à cet e-mail et nous t'aidons.",
    ckSecure: "Paiement sécurisé",
    ckBuying: (n) => `${n} ${n === 1 ? "personne est en train d'acheter" : "personnes sont en train d'acheter"} en ce moment`,
    ckPersonal: "Tes informations",
    ckEmail: "E-mail",
    ckEmailHelp: "C'est ici que tu recevras ton contenu juste après l'achat",
    ckFirstName: "Prénom",
    ckLastName: "Nom",
    ckPhone: "Téléphone",
    ckPayMethod: "Moyen de paiement",
    ckPay: (t) => `Payer ${t}`,
    ckProcessing: "Traitement…",
    ckAuthRequired: "Votre banque demande de confirmer le paiement. Touchez à nouveau « Payer » et validez la vérification dans l’application de votre banque, ou utilisez une autre carte.",
    ckPayNotDone: "Le paiement n'a pas abouti. Réessayez ou choisissez un autre moyen de paiement.",
    ckPayFormStuck: "Nous n'avons pas pu charger le formulaire de paiement. Vérifiez votre connexion et réessayez.",
    ckRetry: "Réessayer",
    ckAddToOrder: "+ Ajouter à ma commande",
    ckAdded: "✓ Ajouté",
    ckBumpsTitle: "AJOUTE À TA COMMANDE",
    ckExpires: (t) => `L'offre expire dans ${t}`,
    ckSummary: "Récapitulatif de la commande",
    ckIncludesFree: "INCLUS GRATUITEMENT",
    ckFree: "GRATUIT",
    ckTotal: "Total",
    ckVat: (p) => `TVA (${p} %)`,
    ckSave: (x) => `Tu économises ${x}`,
    ckSecurePay: "Paiement sécurisé",
    ckSoldBy: "Vendu par",
    ckTerms: "Conditions générales",
    ckPrivacy: "Politique de confidentialité",
    ckRefunds: "Remboursements",
    ckStatement: (n) => `Sur ton relevé bancaire, l'achat apparaîtra sous le nom ${n}.`,
    ckOrPayOther: "ou payer autrement",
    ckSupport: "Assistance",
    ckAmountsIn: (c) => `Montants en ${c}.`,
    ckSecureProcessed: "Paiement traité de façon sécurisée.",
  },
  de: {
    thanksTitle: "Danke!",
    thanksTitleNamed: "Danke",
    ready: "ist bereit.",
    alsoSent: "Wir haben es dir auch geschickt an",
    download: "Herunterladen",
    included: "In deiner Bestellung enthalten:",
    emailHelp: "Keine E-Mail da? Schau im Spam-Ordner nach. Der Link oben funktioniert so oder so.",
    processing: "Deine Zahlung wird verarbeitet",
    processingBody: "Manche Zahlungsarten brauchen bis zu 24 Stunden. Sobald sie bestätigt ist, schicken wir dir den Zugang per E-Mail.",
    notFound: "Wir finden deine Bestellung nicht",
    missingId: "Kauf-ID fehlt",
    guarantee: (d) => `${d} Tage Garantie`,
    upsellKicker: "Angebot nur für Käufer, die gerade bestellt haben",
    upsellAdd: "Ja, zu meiner Bestellung hinzufügen",
    upsellNo: "Nein, danke",
    upsellOneClick: "Ein Klick: Wir nutzen die Karte, mit der du gerade bezahlt hast. Nichts neu eingeben.",
    upsellAdded: "Zu deiner Bestellung hinzugefügt",
    continueToDownloads: "Zu meinen Downloads",
    upsellFailed: "Wir konnten deine Karte nicht belasten. Deine Bestellung ist trotzdem bestätigt.",
    mailSubject: (s) => `Dein Download von ${s} ist bereit`,
    mpAviso: "Du bezahlst bei Mercado Pago – Karte, Raten oder bar. Danach kommst du hierher zurück.",
    dlBadLink: "Ungültiger Link",
    dlNotFound: "Bestellung nicht gefunden",
    dlCheckLink: "Prüfe den Link in der E-Mail.",
    dlRefunded: "Diese Bestellung wurde erstattet.",
    dlPending: (s) => `Die Zahlung ist noch nicht eingegangen. Wenn du schon bezahlt hast, schreib uns an ${s}.`,
    dlNotInOrder: (s) => `Dieses Produkt gehört nicht zur Bestellung. Schreib uns an ${s}.`,
    mailHi: (n) => (n ? `Hallo ${n},` : "Hallo,"),
    mailReady: (s) => `Dein Material von <strong>${s}</strong> ist bereit.`,
    mailOpen: (p) => `${p} öffnen`,
    mailIncluded: "In deiner Bestellung enthalten:",
    mailFallback: "Wenn der Button nicht funktioniert, kopiere diesen Link:",
    mailGuarantee: (d) =>
      `${d} Tage Garantie bei echten Problemen mit dem Produkt: Antworte auf diese E-Mail und erzähl uns, was passiert ist.`,
    mailOrder: "Bestellung",
    mailSupport: "Brauchst du Hilfe? Antworte auf diese E-Mail.",
    mailPreheader: (p) => `${p} ist bereit: mit einem Klick hier öffnen.`,
    mailHeadline: "Dein Material ist bereit",
    mailThanks: (n, s) => `${n ? `Hallo ${n}, danke` : "Danke"} für deinen Kauf bei ${s}.`,
    mailYourOrder: "Deine Bestellung",
    mailDownload: "Herunterladen",
    mailInside: "Im Ordner",
    presaleNote: (d) => `📦 Vorverkauf · kommt innerhalb von ${PLAZO.de(d)} per E-Mail`,
    presaleBadge: (d) => `Kommt in ${PLAZO.de(d)}`,
    mailPresaleTitle: `Dein Buch ist unterwegs`,
    mailPresaleBody: (d) => `Dein Exemplar ist in der finalen Durchsicht vor der Veröffentlichung. Es kommt innerhalb von ${PLAZO.de(d)} per E-Mail an diese Adresse — du musst nichts tun.`,
    mailSubjectPresale: (s) => `Deine Bestellung bei ${s} ist bestätigt`,
    mailPreheaderPresale: (p, d) => `${p} ist unterwegs — innerhalb von ${PLAZO.de(d)}.`,
    mailHeadlinePresale: `Deine Bestellung ist bestätigt`,
    mailPaid: "Bezahlt",
    mailGuaranteeTitle: (d) => `${d} Tage Garantie`,
    mailGuaranteeBody: "Wenn es ein echtes Problem gibt (eine Datei lässt sich nicht öffnen oder der Inhalt entspricht nicht der Beschreibung), antworte auf diese E-Mail und erzähl uns, was passiert ist: Wir lösen es oder erstatten dir den Betrag. Es ist ein digitales PDF und es wird nichts verschickt: Ein erwartetes gedrucktes Buch oder eine Meinungsänderung nach dem Download sind kein Erstattungsgrund.",
    mailTip: "Tipp: Speichere den Ordner in deinem Google Drive, dann hast du ihn immer dabei, auch offline.",
    recSubject: (p) => `${p} liegt noch in deinem Warenkorb`,
    recPreheader: "Deine Bestellung wartet noch auf dich, zum gleichen Preis.",
    recHeadline: "Hast du etwas vergessen?",
    recBody: (p) => `Du hast den Kauf von ${p} begonnen, aber nicht abgeschlossen. Wir haben ihn für dich aufbewahrt, zum gleichen Preis.`,
    recCta: "Kauf abschließen",
    recFoot: "Wenn es ein Problem mit der Zahlung gab, antworte auf diese E-Mail und wir helfen dir.",
    ckSecure: "Sicherer Checkout",
    ckBuying: (n) => `${n} ${n === 1 ? "Person kauft" : "Personen kaufen"} gerade`,
    ckPersonal: "Deine Daten",
    ckEmail: "E-Mail",
    ckEmailHelp: "Hierhin schicken wir dir dein Material direkt nach dem Kauf",
    ckFirstName: "Vorname",
    ckLastName: "Nachname",
    ckPhone: "Telefon",
    ckPayMethod: "Zahlungsart",
    ckPay: (t) => `${t} bezahlen`,
    ckProcessing: "Wird verarbeitet…",
    ckAuthRequired: "Deine Bank möchte, dass du die Zahlung bestätigst. Tippe noch einmal auf „Bezahlen“ und bestätige die Prüfung in deiner Banking-App, oder nimm eine andere Karte.",
    ckPayNotDone: "Die Zahlung wurde nicht abgeschlossen. Versuch es noch einmal oder wähle eine andere Zahlungsart.",
    ckPayFormStuck: "Das Zahlungsformular konnte nicht geladen werden. Prüf deine Verbindung und versuch es erneut.",
    ckRetry: "Erneut versuchen",
    ckAddToOrder: "+ Zur Bestellung hinzufügen",
    ckAdded: "✓ Hinzugefügt",
    ckBumpsTitle: "ZU DEINER BESTELLUNG HINZUFÜGEN",
    ckExpires: (t) => `Angebot endet in ${t}`,
    ckSummary: "Bestellübersicht",
    ckIncludesFree: "GRATIS DABEI",
    ckFree: "GRATIS",
    ckTotal: "Gesamt",
    ckVat: (p) => `MwSt. (${p}%)`,
    ckSave: (x) => `Du sparst ${x}`,
    ckSecurePay: "Sichere Zahlung",
    ckSoldBy: "Verkauft von",
    ckTerms: "AGB",
    ckPrivacy: "Datenschutzerklärung",
    ckRefunds: "Rückerstattung",
    ckStatement: (n) => `Auf deiner Abrechnung erscheint der Kauf als ${n}.`,
    ckOrPayOther: "oder anders bezahlen",
    ckSupport: "Support",
    ckAmountsIn: (c) => `Beträge in ${c}.`,
    ckSecureProcessed: "Zahlung sicher verarbeitet.",
  },
};

/**
 * Idioma de la página para un comprador, como hace la plataforma anterior:
 *   1. el idioma fijo del checkout, si tiene uno;
 *   2. el de su país (por IP): quien abre desde Italia lo ve en italiano;
 *   3. el del navegador, para los países sin idioma propio en la lista;
 *   4. el de la tienda.
 */
export function pickLocale(o: { fixed?: string | null; acceptLanguage?: string | null; country?: string | null; storeDefault?: string | null }): Locale {
  const ok = (l?: string | null): l is Locale => !!l && (LOCALES as readonly string[]).includes(l);
  if (ok(o.fixed)) return o.fixed;
  const cc = o.country?.toUpperCase();
  if (cc && COUNTRY_LOCALE[cc]) return COUNTRY_LOCALE[cc];
  const fromBrowser = browserLocale(o.acceptLanguage);
  if (fromBrowser) return fromBrowser;
  if (ok(o.storeDefault)) return o.storeDefault;
  return "en";
}

/** El primer idioma soportado de Accept-Language, o null si ninguno. */
export function browserLocale(header?: string | null): Locale | null {
  if (!header) return null;
  const wanted = header
    .split(",")
    .map((part) => {
      const [tag, q] = part.trim().split(";q=");
      return { tag: tag.toLowerCase(), q: q ? parseFloat(q) : 1 };
    })
    .sort((a, b) => b.q - a.q);
  for (const { tag } of wanted) {
    if (tag.startsWith("it")) return "it";
    if (tag.startsWith("fr")) return "fr";
    if (tag.startsWith("de")) return "de";
    if (tag.startsWith("pt")) return "pt-BR";
    if (tag.startsWith("es")) return "es";
    if (tag.startsWith("en")) return "en";
  }
  return null;
}

/** Formatea importes en la moneda y el idioma del comprador. */
export function money(amount: number, currency: string, locale: Locale) {
  // Dólares en español con formato latinoamericano ("US$ 27", no "27 US$"):
  // quien paga en USD en español es casi siempre de Latinoamérica.
  const tag = locale === "pt-BR" ? "pt-BR" : locale === "it" ? "it-IT" : locale === "fr" ? "fr-FR" : locale === "de" ? "de-DE"
    : locale === "sv" ? "sv-SE" : locale === "cs" ? "cs-CZ"
    : locale === "es" ? (currency.toUpperCase() === "USD" ? "es-AR" : "es-ES") : "en-US";
  return new Intl.NumberFormat(tag, {
    style: "currency",
    currency: currency.toUpperCase(),
    minimumFractionDigits: Number.isInteger(amount) ? 0 : 2,
  }).format(amount);
}
