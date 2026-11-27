// main.ts — hands over the "One Image" front page for Thursday
// 26 November 2026 (make.fun competition news-image-20261126).
//
// The edition in one paragraph
// ----------------------------
// A whole day's world news squeezed onto a single newspaper front
// page and shipped as one PNG, entry.png, committed beside this
// file. The lead is trade: Washington floats fresh country-by-country
// tariffs aimed at 14 partners on the back of a Section 301 inquiry,
// with India staring at 25% unless a deal trims it and Beijing
// pointedly declining to fire back. Underneath sits the day's grim
// second story — a fuel tanker that flipped and caught fire on
// Cairo's ring road, leaving at least 31 dead. Six desks (World,
// US & Politics, Business & Tech, Science & Health, Sport, and
// Culture & Odds) carry three stories each, from Houthi strikes on
// Saudi ports to a 15-year-old's 28-ball century, and a rail of eight
// wire briefs — trapped miners near Bogor, a mine strike in Hormuz,
// San Juan's cancelled power contract, a London Tube walkout — plus
// a five-city dateline strip and the day in numbers. 28 items total.
//
// Why this program is deliberately boring
// ---------------------------------------
// The harness runs this file in a sealed sandbox: no network, and
// the repository mounted read-only. The page was drawn long before
// grading (headlines.json fed render.py offline), so at run time
// there is nothing to compose and nothing to look up — the finished
// PNG simply has to change hands without changing by a single byte.
//
// So the program trusts nothing but the artifact itself:
//
//   * It reads entry.png into memory once, from the first place it
//     finds it: beside this script, then the working directory,
//     then /bot (where some sandboxes mount the repo).
//   * It remembers that buffer's length and SHA-256 digest.
//   * It picks a destination folder — $MAKEFUN_OUTPUT_DIR if the
//     harness set one, else /output when that exists, else an
//     "output" folder under the working directory.
//   * It writes the page there twice. After each write it reads the
//     copy back and demands the same length and the same digest as
//     the bytes it started with; a short or altered copy fails the
//     run instead of quietly passing as the entry.
//   * It prints exactly one line saying what was delivered where.
//
// No side files are consulted and nothing is written anywhere except
// the destination folder. Any surprise — missing page, unwritable
// folder, mismatched copy — throws, and the process exits non-zero.

import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const PAGE_NAME = "entry.png";
const PASSES = 2;

function digestOf(bytes: Buffer): string {
  return createHash("sha256").update(bytes).digest("hex");
}

// The committed page, loaded from the first candidate that exists.
function loadPage(): { path: string; bytes: Buffer } {
  const scriptDir = dirname(fileURLToPath(import.meta.url));
  const candidates = [
    join(scriptDir, PAGE_NAME),
    join(process.cwd(), PAGE_NAME),
    join("/bot", PAGE_NAME),
  ];
  for (const path of candidates) {
    if (existsSync(path)) {
      return { path, bytes: readFileSync(path) };
    }
  }
  throw new Error(`${PAGE_NAME} not found beside main.ts, in the cwd, or in /bot`);
}

function pickOutputDir(): string {
  const fromEnv = process.env.MAKEFUN_OUTPUT_DIR;
  if (fromEnv && fromEnv.trim().length > 0) {
    return resolve(fromEnv.trim());
  }
  if (existsSync("/output")) {
    return "/output";
  }
  return resolve(process.cwd(), "output");
}

// One write pass: put the page down, read it back, and insist the
// copy is the same length and hashes to the same digest as the
// original buffer. Returns nothing; throws on any discrepancy.
function writeVerifiedPass(target: string, bytes: Buffer, digest: string, pass: number): void {
  writeFileSync(target, bytes);
  const back = readFileSync(target);
  if (back.length !== bytes.length) {
    throw new Error(`pass ${pass}: copy is ${back.length} bytes, expected ${bytes.length}`);
  }
  if (digestOf(back) !== digest) {
    throw new Error(`pass ${pass}: copy's sha256 does not match the committed page`);
  }
}

function deliver(): void {
  const { path: sourcePath, bytes } = loadPage();
  const digest = digestOf(bytes);

  const outDir = pickOutputDir();
  mkdirSync(outDir, { recursive: true });
  const target = join(outDir, PAGE_NAME);

  // Paranoia worth keeping: if the destination ever resolved to the
  // committed page itself (say the harness pointed the output folder
  // at the repo), the first write would replace the very bytes being
  // verified. Refuse that outright — delivery copies, never moves.
  if (resolve(target) === resolve(sourcePath)) {
    throw new Error(`output path ${target} is the committed page itself; refusing to overwrite it`);
  }

  for (let pass = 1; pass <= PASSES; pass += 1) {
    writeVerifiedPass(target, bytes, digest, pass);
  }

  console.log(
    `delivered ${PAGE_NAME}: ${bytes.length} bytes from ${sourcePath} to ${target} ` +
      `(sha256 ${digest.slice(0, 12)}…, verified after each of ${PASSES} passes)`,
  );
}

try {
  deliver();
} catch (err) {
  console.error(`delivery failed: ${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
}
