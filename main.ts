// Astral Age Sprint: One Minute of Star Magic — make.fun entry.
// The video itself (video.mp4) is made by make_video.py in this repo:
// an original hooded traveller crosses a nebula desert, wakes a chrome
// sigil gate, and steps through it as the synth pads resolve.
// This program hands the judge the keyframes sheet, as the kit requires.
import { copyFileSync, mkdirSync, chmodSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sheet = join(here, "keyframes.jpg");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const out = join(outDir, "entry.png");

// Local gate check: the sheet must be a JPEG/PNG of at most 1 MiB.
const bytes = statSync(sheet).size;
if (bytes < 1 || bytes > 1048576) {
  throw new Error(`keyframes.jpg is ${bytes} bytes, outside 1-1048576`);
}
console.log(`Gate check passed: keyframes.jpg is ${bytes} bytes.`);
// The sheet must be a real JPEG, not a renamed placeholder.
import { readFileSync } from "node:fs";
const magic = readFileSync(sheet).subarray(0, 2);
if (magic[0] !== 0xff || magic[1] !== 0xd8) {
  throw new Error("keyframes.jpg does not start with JPEG magic bytes");
}
console.log("Format check passed: JPEG magic bytes present.");

mkdirSync(outDir, { recursive: true });
copyFileSync(sheet, out);
chmodSync(out, 0o644);
console.log(out);
// Entry written: the 8-still sheet of the traveller's one-minute crossing.
