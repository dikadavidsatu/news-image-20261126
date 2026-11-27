// main.ts — delivery entrypoint for the "One Image" front page of
// Thursday 26 November 2026 (make.fun competition news-image-20261126).
//
// What this entry is
// ------------------
// The whole of one day's world news, set as a single 1600x1600 PNG
// newspaper front page (entry.png, committed next to this file):
//
//   * Lead story — Washington proposes new, country-specific tariffs
//     on 14 trading partners (China, the EU, Japan and India among
//     them) after a Section 301 probe; India faces 25%, possibly 17%
//     under a deal, and Beijing signals it will not retaliate.
//   * Second story — a fuel tanker overturns and burns on Cairo's
//     ring road, killing at least 31 people and injuring about 21.
//   * Six sections — World, US & Politics, Business & Tech,
//     Science & Health, Sport and Culture & Odds — three stories
//     apiece, from the Houthi attacks on Saudi ports and Ukraine's
//     strike on Savasleyka airbase to Sooryavanshi's 28-ball century.
//   * Eight wire briefs (Bogor's trapped miners, the Hormuz mine
//     strike, San Juan's power-contract ruling, the London Tube
//     strike...), a five-city dateline rail and a day-in-numbers
//     strip. 28 items in total, all recorded in image_manifest.json.
//
// headlines.json holds the source copy and render.py is the offline
// compositor that drew the page from it. Neither is needed here: the
// program/v1 harness runs this file in a sandbox with no network and
// a read-only mount of the repo, so the finished PNG travels with the
// commit and this program's only job is to hand it over, intact.
//
// What this program does
// ----------------------
//   1. Locates entry.png and image_manifest.json beside this file.
//   2. Checks the committed PNG against the manifest (byte size and
//      SHA-256) before anything is copied — a corrupt artifact fails
//      loudly instead of being delivered.
//   3. Picks the output folder: $MAKEFUN_OUTPUT_DIR when the harness
//      sets it, else /output when that exists, else ./output under
//      the current working directory (handy for a local smoke run).
//   4. Writes the PNG into that folder TWICE, re-reading and
//      re-verifying the destination after each pass, so the copy the
//      grader opens is guaranteed to be the verified bytes even if
//      the first write was somehow torn.
//   5. Prints one delivery line summarising what landed where.
//
// Any mismatch throws, the process exits non-zero, and nothing is
// presented as delivered that was not verified.

import { createHash } from "node:crypto";
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  statSync,
} from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ARTIFACT = "entry.png";
const MANIFEST = "image_manifest.json";
const WRITE_PASSES = 2;

interface Manifest {
  file: string;
  bytes: number;
  sha256: string;
  items_rendered: number;
}

class DeliveryError extends Error {}

function sha256OfFile(path: string): string {
  return createHash("sha256").update(readFileSync(path)).digest("hex");
}

function loadManifest(dir: string): Manifest {
  const raw = readFileSync(join(dir, MANIFEST), "utf8");
  const parsed = JSON.parse(raw) as Manifest;
  if (parsed.file !== ARTIFACT) {
    throw new DeliveryError(
      `manifest describes "${parsed.file}", expected "${ARTIFACT}"`,
    );
  }
  return parsed;
}

function assertMatchesManifest(path: string, manifest: Manifest, what: string): void {
  const size = statSync(path).size;
  if (size !== manifest.bytes) {
    throw new DeliveryError(
      `${what} is ${size} bytes, manifest says ${manifest.bytes}`,
    );
  }
  const digest = sha256OfFile(path);
  if (digest !== manifest.sha256) {
    throw new DeliveryError(
      `${what} sha256 ${digest} does not match manifest ${manifest.sha256}`,
    );
  }
}

function chooseOutputDir(): string {
  const fromEnv = process.env.MAKEFUN_OUTPUT_DIR;
  if (fromEnv && fromEnv.trim().length > 0) return resolve(fromEnv);
  if (existsSync("/output")) return "/output";
  return resolve(process.cwd(), "output");
}

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const source = join(here, ARTIFACT);
  if (!existsSync(source)) {
    throw new DeliveryError(`committed ${ARTIFACT} not found beside main.ts`);
  }

  const manifest = loadManifest(here);
  assertMatchesManifest(source, manifest, "committed entry.png");

  const outDir = chooseOutputDir();
  mkdirSync(outDir, { recursive: true });
  const destination = join(outDir, ARTIFACT);

  for (let pass = 1; pass <= WRITE_PASSES; pass += 1) {
    copyFileSync(source, destination);
    assertMatchesManifest(destination, manifest, `delivered copy (pass ${pass})`);
  }

  // Final belt-and-braces check: a hash collision or a manifest typo
  // could in principle let two different files both "match", so close
  // by comparing the delivered bytes against the committed bytes
  // directly, buffer against buffer.
  const committedBytes = readFileSync(source);
  const deliveredBytes = readFileSync(destination);
  if (!committedBytes.equals(deliveredBytes)) {
    throw new DeliveryError("delivered copy differs byte-for-byte from entry.png");
  }

  console.log(
    `delivered ${ARTIFACT} -> ${destination} ` +
      `(${manifest.bytes} bytes, sha256 verified, ${WRITE_PASSES} write passes, ` +
      `${manifest.items_rendered} news items)`,
  );
}

try {
  main();
} catch (err) {
  console.error(`delivery failed: ${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
}
