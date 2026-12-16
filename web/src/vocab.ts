/** Plain-language labels for vocabulary codes, read from contract/vocabulary.json (port of game/vocab.py). */
import { VOCAB } from "./content";

export const VERSION: string = VOCAB.vocabulary_version;

export const DIM_TITLES: Record<string, string> = {
  data: "WHAT", precision: "HOW EXACT", recipient: "WHO GETS IT",
  purpose: "WHY", retention: "HOW LONG", processing: "WHAT THEY DO",
};
export const DIM_HELP: Record<string, string> = {
  data: "The kind of personal data the app wants.",
  precision: "How detailed it is. A city says less than a street; a total says nothing about you alone.",
  recipient: "Who receives it. The app itself, a contractor working for the app, another company, or the public.",
  purpose: "What it will be used for. Making the app work is different from ads, selling it, or training AI.",
  retention: "How long it is kept before it is deleted.",
};
export const SLIP_ORDER = ["data", "precision", "recipient", "purpose", "retention"];
export const CORE = ["data", "recipient", "purpose", "retention"];
const CHECKED = ["data", "recipient", "purpose", "retention", "precision"];

export function known(dim: string, term: string) {
  return term === "unknown" || term in (VOCAB.dimensions[dim]?.terms ?? {});
}

export function checkAlternative(alt: any): string[] {
  const errs = CORE.filter((d) => !(d in alt)).map((d) => `missing ${d}`);
  for (const d of CHECKED) if (d in alt && !known(d, alt[d])) errs.push(`unknown ${d} term '${alt[d]}'`);
  return errs;
}

export function label(dim: string, term: string): string {
  if (term === "unknown") return "Not stated";
  const table = VOCAB.dimensions[dim]?.terms ?? {};
  let t = term;
  while (t) {
    if (t in table) return table[t].label;
    t = t.includes(".") ? t.slice(0, t.lastIndexOf(".")) : "";
  }
  return term.replace(/_/g, " ").replace(/\./g, " / ");
}

/** [dimension, title, label] in display order. Precision defaults to Exact. */
export function slipRows(alt: any): [string, string, string][] {
  const rows: [string, string, string][] = [];
  for (const d of SLIP_ORDER) {
    if (d === "precision") rows.push([d, DIM_TITLES[d], label(d, alt.precision ?? "exact")]);
    else if (d in alt) rows.push([d, DIM_TITLES[d], label(d, alt[d])]);
  }
  return rows;
}

/** 'purpose.advertising.personalised' -> 'WHY: Personalised ads'. */
export function featureLabel(key: string) {
  const i = key.indexOf(".");
  const dim = key.slice(0, i), term = key.slice(i + 1);
  return `${DIM_TITLES[dim] ?? dim}: ${label(dim, term)}`;
}
