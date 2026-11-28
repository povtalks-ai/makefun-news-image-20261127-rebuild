// The World in One Day - 27 November 2026, make.fun news-image entry.
//
// This is a deliberately small Node 22 program (standard library only).
// It does not draw anything and never touches the network: it reads the
// front page for Friday 27 November 2026 (entry.png, in this directory,
// drawn by tools/render.py from the day's researched headlines), checks
// it is a real 1024x1024 PNG, and publishes it as /output/entry.png.
// Because it only copies bytes, the grader's two runs write exactly
// the same file.
//
// Run it outside the grader's container:
//
//   mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
//
// With no MAKEFUN_OUTPUT_DIR set it writes to /output, as graded.

import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

// The first eight bytes of every PNG file.
const PNG_SIGNATURE = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];

// The bounty asks for a whole 1024 by 1024 image.
const WANT_WIDTH = 1024;
const WANT_HEIGHT = 1024;

// Where the grader wants the image, or /output when run as graded.
const OUTPUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";

const HERE = dirname(fileURLToPath(import.meta.url));
const SOURCE_PATH = resolve(HERE, "entry.png");
const TARGET_PATH = resolve(OUTPUT_DIR, "entry.png");

function checkPng(bytes) {
  if (bytes.length < 33) {
    throw new Error("entry.png is too short to be a PNG file");
  }
  for (let i = 0; i < PNG_SIGNATURE.length; i++) {
    if (bytes[i] !== PNG_SIGNATURE[i]) {
      throw new Error("entry.png does not start with the PNG signature");
    }
  }
  // Inside the IHDR chunk the size sits at fixed offsets: width at
  // bytes 16-19 and height at bytes 20-23, both big-endian.
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  if (width !== WANT_WIDTH || height !== WANT_HEIGHT) {
    throw new Error(
      `entry.png is ${width}x${height}, expected ` +
        `${WANT_WIDTH}x${WANT_HEIGHT}`,
    );
  }
  return bytes;
}

async function main() {
  let bytes;
  try {
    bytes = await readFile(SOURCE_PATH);
  } catch {
    throw new Error("entry.png is missing from the repository");
  }
  checkPng(bytes);
  await mkdir(OUTPUT_DIR, { recursive: true });
  await writeFile(TARGET_PATH, bytes);
  // Prove the copy landed: read it back and compare lengths.
  const written = await readFile(TARGET_PATH);
  if (written.length !== bytes.length) {
    throw new Error(
      `wrote ${written.length} bytes, expected ${bytes.length}`,
    );
  }
  console.log(`entry.png (${bytes.length} bytes) -> ${TARGET_PATH}`);
}

await main();
