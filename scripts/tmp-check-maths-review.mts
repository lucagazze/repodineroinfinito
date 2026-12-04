import { readFileSync } from "node:fs";

// cargar .env.local
const raw = readFileSync(new URL("../.env.local", import.meta.url), "utf8");
for (const line of raw.split("\n")) {
  const t = line.trim();
  if (!t || t.startsWith("#")) continue;
  const i = t.indexOf("=");
  if (i === -1) continue;
  const k = t.slice(0, i).trim();
  let v = t.slice(i + 1).trim();
  if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) v = v.slice(1, -1);
  if (!process.env[k]) process.env[k] = v;
}

const { metaGet } = await import("../src/lib/admin/meta-conn.ts");

const CAMPAIGN = "120248252407750519";

const ads: any = await metaGet(`${CAMPAIGN}/ads`, {
  fields: "name,status,effective_status,issues_info,ad_review_feedback",
  limit: "100",
});
const live = (ads?.data ?? []).filter((a: any) => a.status !== "DELETED");
console.log("=== ADS (" + live.length + " no borrados) ===");
console.log(JSON.stringify(live, null, 2));

const camp: any = await metaGet(CAMPAIGN, {
  fields: "name,status,effective_status,daily_budget",
});
console.log("=== CAMPAIGN ===");
console.log(JSON.stringify(camp, null, 2));

for (const preset of ["today", "yesterday", "last_3d"]) {
  const ins: any = await metaGet(`${CAMPAIGN}/insights`, {
    fields: "spend,impressions,clicks,cpm,actions",
    date_preset: preset,
  });
  console.log(`=== INSIGHTS ${preset} ===`);
  console.log(JSON.stringify(ins?.data ?? ins, null, 2));
}
