// Vietnamese date / number formatting (PRD_FRONTEND 10.8).
const TZ = "Asia/Ho_Chi_Minh";

const dateFmt = new Intl.DateTimeFormat("vi-VN", { day: "2-digit", month: "2-digit", year: "numeric", timeZone: TZ });
const oneDecimal = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const twoDecimals = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const intFmt = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });

/** "2026-08-19" or an ISO timestamp → "19/08/2026". A plain date is read as a calendar day, not shifted by time zone. */
export function formatDate(value: string): string {
  const plain = /^\d{4}-\d{2}-\d{2}$/.test(value);
  return dateFmt.format(new Date(plain ? `${value}T12:00:00+07:00` : value));
}

/** 10703.5 ms → "10,7 giây". */
export function formatSeconds(ms: number): string {
  return `${oneDecimal.format(ms / 1000)} giây`;
}

/** 31090.1 ms → "31,1 s" (stat tiles). */
export function formatSecondsShort(ms: number): string {
  return `${oneDecimal.format(ms / 1000)} s`;
}

/** 20.8 → "20,8 ms". */
export function formatMs(ms: number): string {
  return `${oneDecimal.format(ms)} ms`;
}

/** 2459 → "2.459". */
export function formatInt(n: number): string {
  return intFmt.format(n);
}

/** 0.18 → "0,18". */
export function formatScore(n: number): string {
  return twoDecimals.format(n);
}

/** Calendar day of an ISO timestamp in Vietnam time, as "YYYY-MM-DD". */
export function vnDay(value: string | Date): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(typeof value === "string" ? new Date(value) : value);
}

const longDateFmt = new Intl.DateTimeFormat("vi-VN", {
  weekday: "long",
  day: "2-digit",
  month: "long",
  year: "numeric",
  timeZone: TZ,
});

/** "Thứ Bảy, 07 tháng 11, 2026" (TopBar of pages without a conversation title). */
export function formatLongDate(value: Date): string {
  const s = longDateFmt.format(value);
  return s.charAt(0).toUpperCase() + s.slice(1);
}
