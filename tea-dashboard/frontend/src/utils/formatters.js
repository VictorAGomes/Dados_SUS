export const fmtNum = (n) =>
  n == null ? "—" : Number(n).toLocaleString("pt-BR");

export const fmtBRL = (n) =>
  n == null
    ? "—"
    : Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });

export const fmtPct = (n, decimals = 1) =>
  n == null ? "—" : `${Number(n).toFixed(decimals)}%`;

export const fmtBRLCompact = (n) => {
  if (n == null) return "—";
  if (n >= 1_000_000_000) return `R$ ${(n / 1_000_000_000).toFixed(1)}B`;
  if (n >= 1_000_000) return `R$ ${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `R$ ${(n / 1_000).toFixed(0)}K`;
  return fmtBRL(n);
};
