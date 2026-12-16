/** Game content and the contract, read from the same files the pygame prototype uses. */
import campaign from "../../content/shift/campaign.json";
import apps from "../../content/shift/apps.json";
import town from "../../content/shift/town.json";
import calibration from "../../content/calibration/scenarios.json";
import vocabulary from "../../contract/vocabulary.json";
import phone from "../../content/shift/phone.json";
import banner from "../../content/intro/banner.json";
import researchConsent from "../../content/intro/research_consent.json";

const levels = import.meta.glob("../../content/education/level*.json", { eager: true, import: "default" }) as Record<string, any>;
const schemas = import.meta.glob("../../contract/schemas/*.schema.json", { eager: true, import: "default" }) as Record<string, any>;

export const CONTENT = {
  campaign: campaign as any,
  apps: apps as any,
  town: town as any,
  calibration: calibration as any,
  phone: phone as any,
  banner: banner as any,
  researchConsent: researchConsent as any,
};

export const VOCAB = vocabulary as any;

/** [file name, chapter] sorted like sorted(glob("level*.json")). */
export function chapters(): [string, any][] {
  return Object.entries(levels)
    .map(([p, d]) => [p.split("/").pop()!, d] as [string, any])
    .sort((a, b) => a[0].localeCompare(b[0], undefined, { numeric: true }));
}

export function chapter(file: string): any {
  const hit = chapters().find(([f]) => f === file);
  if (!hit) throw new Error(`no chapter ${file}`);
  return JSON.parse(JSON.stringify(hit[1]));
}

export function schemaFiles(): Record<string, any> {
  const out: Record<string, any> = {};
  for (const [p, s] of Object.entries(schemas)) out[p.split("/").pop()!] = s;
  return out;
}
