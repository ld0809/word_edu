'use strict'
// Convert AI mnemonic images from PNG to WebP for web deployment.
//
// Why: 1024x1024 PNGs average ~1.08MB each; the study card renders them at
// max 360x260px, so 512x512 WebP q=82 (sharp/libwebp) is plenty crisp for
// retina and shrinks the asset by ~98% (~17KB/file). The server's image
// manifest at server/src/learning/word-image-manifest.ts already accepts
// .webp alongside .png/.jpg, so no server changes are needed.
//
// This script is non-destructive by default: it writes .webp files next to
// the .png files and only moves PNGs to the local backup dir when
// --move-originals is passed. That keeps the operation safe to re-run and
// makes the WebP output easy to inspect before committing.
//
// Run via: NODE_PATH=$HOME/.workbuddy/binaries/node/workspace/node_modules \
//   node scripts/optimize_ai_word_images.cjs [--move-originals]
const { existsSync } = require('node:fs')
const { mkdir, readdir, rename, stat } = require('node:fs/promises')
const { basename, extname, join, resolve } = require('node:path')
const { createRequire } = require('node:module')
const requireFromWorkspace = createRequire('/Users/lidan/.workbuddy/binaries/node/workspace/node_modules/')
const sharp = requireFromWorkspace('sharp')

const ROOT = resolve(__dirname, '..')
const SRC_DIR = join(ROOT, 'frontend/public/images/ai-words')
const BACKUP_DIR = join(ROOT, 'data/ai-words-png-original')

const TARGET_SIZE = 512
const QUALITY = 82
const EFFORT = 4 // sharp's default; higher = better compression but slower
const LARGE_FILE_WARN_KB = 300 // sanity: typical converted file is ~15-25KB

const moveOriginals = process.argv.includes('--move-originals')

async function main() {
  if (!existsSync(SRC_DIR)) {
    console.error(`Source dir not found: ${SRC_DIR}`)
    process.exit(1)
  }

  const files = await readdir(SRC_DIR)
  const pngs = files.filter((f) => f.toLowerCase().endsWith('.png'))
  const existingWebps = new Set(
    files.filter((f) => f.toLowerCase().endsWith('.webp')).map((f) => basename(f, '.webp')),
  )
  console.log(`[optimize] ${pngs.length} PNGs found, ${existingWebps.size} WebPs already present`)

  let converted = 0
  let skipped = 0
  let failed = 0
  let totalIn = 0
  let totalOut = 0
  const failures = []

  for (const file of pngs) {
    const src = join(SRC_DIR, file)
    const stem = basename(file, extname(file))
    const dst = join(SRC_DIR, `${stem}.webp`)

    if (existingWebps.has(stem)) {
      skipped++
      continue
    }

    try {
      const inStat = await stat(src)
      const info = await sharp(src)
        .resize(TARGET_SIZE, TARGET_SIZE, { fit: 'inside' })
        .webp({ quality: QUALITY, effort: EFFORT })
        .toFile(dst)

      if (info.width !== TARGET_SIZE || info.height !== TARGET_SIZE) {
        throw new Error(`unexpected size ${info.width}x${info.height}`)
      }
      if (info.size > LARGE_FILE_WARN_KB * 1024) {
        console.warn(`[optimize] WARN: ${file} -> ${(info.size / 1024).toFixed(1)}KB (large)`)
      }

      totalIn += inStat.size
      totalOut += info.size
      converted++
      if (converted % 100 === 0) {
        console.log(`[optimize] progress: ${converted}/${pngs.length}`)
      }
    } catch (err) {
      console.error(`[optimize] FAIL: ${file} - ${err.message}`)
      failures.push({ file, error: err.message })
      failed++
    }
  }

  console.log(`[optimize] converted=${converted} skipped=${skipped} failed=${failed}`)
  if (totalIn > 0) {
    console.log(
      `[optimize] size: ${(totalIn / 1048576).toFixed(1)}MB PNG -> ${(totalOut / 1048576).toFixed(1)}MB WebP (${((1 - totalOut / totalIn) * 100).toFixed(1)}% smaller)`,
    )
  }

  if (failed > 0) {
    console.error(`[optimize] aborting: ${failures.length} failures`)
    for (const f of failures.slice(0, 5)) console.error(`  - ${f.file}: ${f.error}`)
    process.exit(1)
  }

  if (moveOriginals) {
    if (converted === 0 && skipped === 0) {
      console.log('[optimize] no PNGs to move')
      return
    }
    console.log(`[optimize] moving PNGs to backup: ${BACKUP_DIR}`)
    await mkdir(BACKUP_DIR, { recursive: true })
    for (const file of pngs) {
      const src = join(SRC_DIR, file)
      const dst = join(BACKUP_DIR, file)
      if (existsSync(dst)) continue
      await rename(src, dst)
    }
    console.log('[optimize] backup complete')
  } else {
    console.log('[optimize] PNGs left in place; pass --move-originals to relocate them')
  }
}

main().catch((err) => {
  console.error(err)
  process.exit(1)
})
