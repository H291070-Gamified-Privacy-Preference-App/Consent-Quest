/** Checks every document against the contract schemas before it is saved or uploaded
 *  (the browser twin of tools/validate.py). */
import Ajv2020 from "ajv/dist/2020";
import addFormats from "ajv-formats";
import { schemaFiles } from "../content";

const KIND_TO_SCHEMA: Record<string, string> = {
  observation: "observation.schema.json",
  scenario_request: "scenario-request.schema.json",
  profile: "profile.schema.json",
};

let ajv: Ajv2020 | null = null;
function get() {
  if (ajv) return ajv;
  ajv = new Ajv2020({ strict: false, allErrors: true });
  addFormats(ajv);
  for (const s of Object.values(schemaFiles())) ajv.addSchema(s);
  return ajv;
}

/** Returns a list of problems; empty means the document is valid. */
export function validateDoc(doc: any): string[] {
  const file = KIND_TO_SCHEMA[doc?.kind];
  if (!file) return [`unknown kind ${doc?.kind}`];
  const a = get();
  const id = Object.values(schemaFiles()).find((s: any) => s.$id?.endsWith(file))?.$id;
  const v = a.getSchema(id);
  if (!v) return [`schema ${file} not loaded`];
  if (v(doc)) return [];
  return (v.errors ?? []).map((e) => `${e.instancePath || "$"} ${e.message}`);
}
