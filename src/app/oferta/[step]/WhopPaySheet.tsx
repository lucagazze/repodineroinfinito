"use client";

import { useContext, useEffect, useRef, useState, createContext } from "react";
import { loadWhop } from "@whop/elements";
import { WhopElements, Payments, PaymentElement, BrandingElement, usePayments } from "@whop/elements-react";
import { T, money, type Locale } from "@/lib/i18n";
import { acentoDe, idiomaWhop } from "@/lib/whop-acento";
import { PAY_COPY, PAY_STYLE, useBloquearFondo } from "./PaySheet";
import type { WhopSheetData } from "./useOffer";

/**
 * Hoja de pago de respaldo de una oferta post-compra, para las tiendas que
 * cobran con Whop.
 *
 * ES LA MISMA CAJA QUE LA DE STRIPE (mismo CSS, mismos textos, mismo «cerrar
 * es un No, gracias») con otro formulario adentro. Aparece cuando la tarjeta
 * que el comprador dejó guardada en el checkout no se pudo cobrar con 1 clic,
 * o cuando no dejó ninguna.
 *
 * POR QUÉ EXISTE. Hasta el 24/11/2026 el post-pago de una tienda de Whop no
 * tenía respaldo: si el cobro de 1 clic fallaba, se reintentaba una vez igual
 * y después era callejón sin salida. Medido ese mes: 9 compradores apretaron
 * comprar, los 9 fallaron, ninguno tuvo una segunda forma de pagar. La regla
 * del repo —«nunca un error genérico cuando el comprador quiere pagar»— estaba
 * escrita sólo para Stripe.
 *
 * LO QUE SE COBRA NO SALE DE ACÁ. El importe lo calcula /api/upsell/whop con
 * `priceFor(product, order.currency)`. Este formulario manda el token y qué
 * producto; `amountCents` sólo sirve para que Whop dibuje el formulario, y es
 * el NETO (Whop le suma el impuesto encima). Ver src/lib/upsell-sheet.ts.
 *
 * LAS TRES LECCIONES DEL CHECKOUT, HEREDADAS TAL CUAL (ver motor-whop.tsx):
 *   1. La señal de «ya cargó» es `onLoadingChange` de <Payments>, NO el
 *      `onReady` del PaymentElement, que no se dispara.
 *   2. <BrandingElement/> es obligatorio: sin él los campos de la tarjeta se
 *      quedan en su esqueleto gris para siempre. Y además es el aviso legal
 *      de comerciante de registro de Whop.
 *   3. Cerrar la verificación del banco NO es una tarjeta rechazada. Decirle
 *      «no se pudo cobrar» manda a cambiar de tarjeta a quien sólo tenía que
 *      aprobar la verificación: £13,99 perdidas así el 4/11/2026.
 */

// Una sola carga para toda la página: loadWhop() en cada render volvería a
// bajar el script y a recrear los iframes en cada cambio de estado.
const whopElements = loadWhop();

/** El aviso de carga llega al proveedor y lo necesita el formulario, más abajo. */
const Cargando = createContext<{ cargando: boolean; tardo: boolean; reintentar: () => void }>(
  { cargando: true, tardo: false, reintentar: () => {} });

export type WhopPaySheetProps = {
  data: WhopSheetData;
  locale: Locale;
  productName: string;
  buyer: { email: string | null; name: string | null; country: string | null };
  /** Ya cobrado: muestra «Agregado a tu pedido ✓» mientras la oferta avanza. */
  done: boolean;
  /** Para pedirle el cobro al servidor: el servidor decide el importe. */
  pay: (token: string) => Promise<{ ok: boolean; id?: string; clientSecret?: string | null; status?: string; message?: string; code?: string }>;
  returnUrl: () => string;
  /** Cerrar sin pagar = «No, gracias»: sigue al próximo paso. */
  onDecline: () => void;
  onPaid: (pi: string) => Promise<void> | void;
  onError: (code: string) => void;
};

export function WhopPaySheet(p: WhopPaySheetProps) {
  const c = PAY_COPY[p.locale] ?? PAY_COPY.en;
  const amount = money(p.data.shown, p.data.currency, p.locale);

  // No toca `overflow`: ver useBloquearFondo, que explica por qué.
  useBloquearFondo();

  return (
    <div className="psh-bg">
      <style dangerouslySetInnerHTML={PAY_STYLE} />
      <div className="psh" role="dialog" aria-modal="true" aria-label={c.title}>
        {p.done && <div className="psh-ok" role="status"><i>✓</i>{c.added}</div>}
        <div className="psh-h">
          <div>
            <p className="psh-t">{c.title}</p>
            <p className="psh-p">{p.productName ? <>{p.productName} · </> : null}<b>{amount}</b></p>
          </div>
          <button type="button" className="psh-x" aria-label={c.noThanks} onClick={p.onDecline}>×</button>
        </div>
        {/* Al que nunca dejó tarjeta no se le dice que «no pudimos cobrarla». */}
        <p className="psh-note">{p.data.reason === "no_saved_method" ? c.chooseHow : c.savedFailed}</p>
        <Proveedor data={p.data} locale={p.locale} returnUrl={p.returnUrl}>
          <Formulario {...p} amount={amount} copy={c} />
        </Proveedor>
        <button type="button" className="psh-no" onClick={p.onDecline}>{c.noThanks}</button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------- el proveedor

function Proveedor({
  data, locale, returnUrl, children,
}: { data: WhopSheetData; locale: Locale; returnUrl: () => string; children: React.ReactNode }) {
  const [cargando, setCargando] = useState(true);
  const [tardo, setTardo] = useState(false);
  // Cambiarlo fuerza a React a tirar el árbol de Whop y montarlo de cero.
  const [intento, setIntento] = useState(0);
  const temporizador = useRef<number | null>(null);

  // 12 s: con una conexión normal el elemento carga en menos de 2. Pasado ese
  // margen ya no es lentitud, es que algo no va a llegar — y un formulario
  // mudo en la pantalla del cobro pierde la venta sin dejar rastro.
  useEffect(() => {
    if (!cargando) { setTardo(false); return; }
    temporizador.current = window.setTimeout(() => setTardo(true), 12_000);
    return () => { if (temporizador.current) window.clearTimeout(temporizador.current); };
  }, [cargando, intento]);

  const reintentar = () => { setTardo(false); setCargando(true); setIntento((n) => n + 1); };

  return (
    <WhopElements
      elements={whopElements}
      // El verde del botón de pagar de la hoja, traducido a la paleta de Whop.
      appearance={{ theme: { appearance: "light", accentColor: acentoDe("#16a34a") } }}
      locale={idiomaWhop(locale)}
    >
      <Payments
        key={intento}
        accountId={data.accountId}
        currency={data.currency.toLowerCase()}
        // El NETO. Whop le suma el impuesto, igual que al plan del cobro de 1
        // clic. Y de todos modos el importe real lo decide el servidor.
        amount={Math.max(1, data.amountCents)}
        returnUrl={returnUrl()}
        /*
          SIN ACH, por lo mismo que en el checkout: acredita en días hábiles y
          la entrega la dispara el webhook `payment.succeeded`, así que quien
          pagara por ahí leería «agregado a tu pedido» y recibiría el libro la
          semana siguiente.
        */
        paymentMethodConfiguration={{ disabled: ["us_bank_account"] }}
        // La tarjeta nueva queda guardada: el siguiente escalón de la cadena
        // vuelve a ser de 1 clic en vez de pedírsela otra vez.
        setupFutureUsage="off_session"
        onLoadingChange={setCargando}
      >
        <Cargando.Provider value={{ cargando, tardo, reintentar }}>{children}</Cargando.Provider>
      </Payments>
    </WhopElements>
  );
}

// ---------------------------------------------------------- el formulario

function Formulario(p: WhopPaySheetProps & { amount: string; copy: (typeof PAY_COPY)[Locale] }) {
  const payments = usePayments();
  const { cargando, tardo, reintentar } = useContext(Cargando);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [fallo, setFallo] = useState<string | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const t = T[p.locale] ?? T.en;

  async function confirm() {
    if (!payments || busy) return;
    setBusy(true);
    setMsg(null);

    // 1. La referencia de la tarjeta. Los datos no pasan por este código.
    let token: string;
    try {
      const r = await payments.createConfirmationToken({
        billingDetails: { email: p.buyer.email || undefined, name: p.buyer.name || undefined },
      });
      token = (r as { confirmationToken: string }).confirmationToken;
    } catch (e) {
      const m = (e as Error)?.message ?? "";
      // Cerrar la hoja de Apple Pay / Google Pay llega como un rechazo. Es una
      // cancelación, no un fallo: no se le muestra un error rojo a alguien que
      // simplemente se arrepintió.
      if (/cancell?ed|abort/i.test(m)) { setBusy(false); return; }
      p.onError(`token_${m.slice(0, 40).replace(/[^A-Za-z0-9]+/g, "_")}`);
      setMsg(m || p.copy.failed);
      setBusy(false);
      return;
    }

    // 2. El cobro. El servidor decide el importe; acá va el token y nada más.
    const res = await p.pay(token);
    if (!res.ok) {
      p.onError(res.code ?? "pay_failed");
      setMsg(res.message || p.copy.failed);
      setBusy(false);
      return;
    }

    // 3. El banco pide verificar.
    const pendiente = res.status !== "paid" && res.status !== "succeeded";
    if (res.clientSecret && pendiente) {
      try {
        const Whop = await whopElements;
        const whop = Whop({ locale: idiomaWhop(p.locale) });
        const r = await whop.payments.handleNextAction({
          clientSecret: res.clientSecret,
          returnUrl: p.returnUrl(),
        });
        // Si redirigió, el navegador ya se fue: no hay que soltar el botón.
        if (r?.redirected) return;
        const err = r?.lastPaymentError;
        if (err) {
          // El texto REAL de Whop, que ya viene en el idioma del comprador.
          // Un cartel genérico acá costó £13,99 el 6/11/2026: la pasarela
          // decía «The card number is incorrect» y nadie lo mostraba.
          p.onError(err.decline_code ?? err.code ?? "next_action");
          setMsg(err.message || p.copy.failed);
          setBusy(false);
          return;
        }
        if (r?.status) res.status = r.status;
      } catch (e) {
        p.onError("next_action_throw");
        setMsg(((e as Error)?.message || t.ckAuthRequired));
        setBusy(false);
        return;
      }
    }

    // 4. Un estado que no sea cobrado ni en proceso no se festeja.
    const ok = ["paid", "succeeded", "processing", "pending", "open"].includes(String(res.status));
    if (!ok) {
      p.onError(`status_${res.status ?? "?"}`);
      // Cerrar la verificación del banco no es una tarjeta rechazada: el texto
      // correcto le dice que toque Pagar de nuevo, y eso ahora funciona porque
      // la clave de idempotencia va atada al token de cada intento.
      setMsg(String(res.status) === "requires_action" ? t.ckAuthRequired : p.copy.failed);
      setBusy(false);
      return;
    }

    // Sigue «Procesando el pago…» hasta que el servidor confirma el renglón
    // (lo escribe el webhook) y la oferta avanza.
    await p.onPaid(`whop:${res.id}`);
  }

  return (
    <div ref={box}>
      {fallo && <p className="psh-err" role="alert">{fallo}</p>}
      {tardo && !fallo && (
        <p className="psh-err" role="alert">
          {t.ckPayFormStuck}
          <button type="button" onClick={reintentar}>{t.ckRetry}</button>
        </p>
      )}
      {/* El elemento trae su propio aviso de carga; no se tapa con otro. */}
      <PaymentElement onError={(e) => setFallo(e.message || p.copy.failed)} />
      {/* OBLIGATORIO: sin esto los campos no salen nunca de su esqueleto gris. */}
      <BrandingElement />
      <button type="button" className="psh-pay" disabled={busy || !payments || cargando} aria-busy={busy} onClick={confirm}>
        {busy ? p.copy.processing : t.ckPay(p.amount)}
      </button>
      {msg && (
        <div className="psh-err" role="alert">
          {msg}
          <button type="button" onClick={() => { setMsg(null); box.current?.scrollIntoView({ behavior: "smooth", block: "start" }); }}>
            {p.copy.tryOther}
          </button>
        </div>
      )}
      <p className="psh-sec">🔒 {p.copy.secure}</p>
    </div>
  );
}
