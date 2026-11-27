// The World Today — One Image Edition, Thursday 26 November 2026.
//
// Entry point for the program/v1 harness. The artifact under grade
// is entry.png, a single 1024x1024 front page carrying the whole of
// 26 November's news: Washington's proposed tariffs on 14 trading
// partners as the lead, the Cairo ring-road tanker fire as the
// second story, the Bogor mine rescue, the Hormuz mine strike, the
// San Juan power-contract ruling, and the rest of the day's 28 items
// arranged in briefs, datelines, sections and a numbers strip.
//
// Division of labour in this repository:
//
//   headlines.json   the day's wire copy, structured for the page
//   render.py        the offline compositor that drew entry.png
//   entry.png        the finished page, committed
//   main.ts          this file: the run-time delivery step
//
// The grading sandbox offers no network and mounts this repository
// read-only, so nothing is composed at run time. Delivery means:
// find the committed page, copy it into the folder the harness
// names (MAKEFUN_OUTPUT_DIR, else /output, else ./output), and
// prove — by length and by SHA-256 — that what landed is exactly
// what was committed. The copy is made twice; the second pass
// overwrites the first with bytes that have just been verified, so
// the file the harness opens is the verified file. Any disagreement
// throws, the process exits non-zero, and no unverified picture is
// ever presented as the entry.

import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import { copyFile, mkdir, readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const PAGE = "entry.png";

function sha256(bytes: Buffer): string {
  return createHash("sha256").update(bytes).digest("hex");
}

// The committed page sits next to this script; the fallbacks cover
// harness layouts that invoke the program from another directory.
function pagePath(): string {
  const beside = join(dirname(fileURLToPath(import.meta.url)), PAGE);
  const candidates = [beside, join(process.cwd(), PAGE), join("/bot", PAGE)];
  for (const candidate of candidates) {
    if (existsSync(candidate)) return candidate;
  }
  throw new Error(`cannot find the committed ${PAGE}`);
}

function targetDir(): string {
  const named = process.env.MAKEFUN_OUTPUT_DIR;
  if (named && named.trim() !== "") return named;
  return existsSync("/output") ? "/output" : join(process.cwd(), "output");
}

async function verifiedCopy(source: string, target: string): Promise<void> {
  const original = await readFile(source);
  const fingerprint = sha256(original);

  for (let pass = 1; pass <= 2; pass++) {
    await copyFile(source, target);
    const landed = await readFile(target);
    const sameBytes = landed.equals(original);
    if (!sameBytes || landed.length !== original.length || sha256(landed) !== fingerprint) {
      throw new Error(`verification failed on pass ${pass}`);
    }
  }
  console.log(`delivered ${PAGE}: ${original.length} bytes, sha256 ${fingerprint}`);
}

async function run(): Promise<void> {
  const dir = targetDir();
  await mkdir(dir, { recursive: true });
  await verifiedCopy(pagePath(), join(dir, PAGE));
}

run().catch((err) => {
  console.error(err instanceof Error ? err.message : String(err));
  process.exit(1);
});
