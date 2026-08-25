import { closeSync, existsSync, openSync, readdirSync, readFileSync, readSync, statSync } from 'node:fs'
import { basename, extname, relative, resolve } from 'node:path'

const AI_IMAGE_EXTENSIONS = new Set(['.png', '.jpg', '.webp'])
const AI_IMAGE_URL_PREFIX = '/images/ai-words'

interface WordImageManifestEntry {
  wordId?: unknown
  localPath?: unknown
}

interface WordImageManifest {
  entries?: unknown
}

function hasImageSignature(localFile: string, localPath: string): boolean {
  const descriptor = openSync(localFile, 'r')
  try {
    const header = Buffer.alloc(12)
    const bytesRead = readSync(descriptor, header, 0, header.length, 0)
    if (localPath.endsWith('.jpg')) {
      return bytesRead >= 3 && header[0] === 0xff && header[1] === 0xd8 && header[2] === 0xff
    }
    if (localPath.endsWith('.png')) {
      return bytesRead >= 8 && header.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))
    }
    return bytesRead >= 12 && header.subarray(0, 4).equals(Buffer.from('RIFF')) && header.subarray(8, 12).equals(Buffer.from('WEBP'))
  } finally {
    closeSync(descriptor)
  }
}

export function loadWordImageUrls(workspaceRoot: string): ReadonlyMap<string, string> {
  const manifestPath = resolve(workspaceRoot, 'data/word-image-manifest.json')
  const publicRoot = resolve(workspaceRoot, 'frontend/public')
  const imageRoot = resolve(publicRoot, 'images/network')
  if (!existsSync(manifestPath)) return new Map()

  try {
    const manifest = JSON.parse(readFileSync(manifestPath, 'utf8')) as WordImageManifest
    if (!Array.isArray(manifest.entries)) return new Map()
    const urls = new Map<string, string>()
    for (const entry of manifest.entries as WordImageManifestEntry[]) {
      if (typeof entry.wordId !== 'string' || typeof entry.localPath !== 'string') continue
      if (!/^\/images\/network\/[a-z0-9][a-z0-9._-]*\.(jpg|png|webp)$/.test(entry.localPath)) continue
      const localFile = resolve(publicRoot, `.${entry.localPath}`)
      const localPath = relative(imageRoot, localFile)
      if (localPath.startsWith('..') || !existsSync(localFile) || statSync(localFile).size === 0 || !hasImageSignature(localFile, entry.localPath)) continue
      urls.set(entry.wordId, entry.localPath)
    }
    return urls
  } catch {
    return new Map()
  }
}

/** Reload the manifest only when its mtime changes so capture runs take effect without restarting the API. */
export function createWordImageUrlLoader(workspaceRoot: string): () => ReadonlyMap<string, string> {
  const manifestPath = resolve(workspaceRoot, 'data/word-image-manifest.json')
  let cache: ReadonlyMap<string, string> = new Map()
  let mtimeMs = Number.NaN

  return () => {
    const nextMtime = existsSync(manifestPath) ? statSync(manifestPath).mtimeMs : -1
    if (nextMtime !== mtimeMs) {
      cache = loadWordImageUrls(workspaceRoot)
      mtimeMs = nextMtime
    }
    return cache
  }
}

/**
 * AI 生成的单词助记图：按词条 id 直接映射 `frontend/public/images/ai-words/<wordId>.{png,jpg,webp}`。
 * 仅当文件存在且二进制签名合法时返回 URL，其余情况词条无图（不回退到网络图/SVG）。
 *
 * 同一单词在多个单元/册重复出现时共用一张图：除完整 wordId 外，
 * 额外以「去掉教材/单元前缀后的词 slug」注册共享键（如 pep-2019-b2-unit-3-actually → actually），
 * 调用方用 sharedWordImageKey() 做二级查找即可命中。
 */
const WORD_UNIT_PREFIX_PATTERN = /^pep-[a-z0-9]+-[a-z0-9]+-(?:unit-\d+|welcome|wordlist)-/

export function sharedWordImageKey(wordId: string): string {
  return wordId.replace(WORD_UNIT_PREFIX_PATTERN, '')
}

export function loadAiWordImageUrls(workspaceRoot: string): ReadonlyMap<string, string> {
  const aiImageDirectory = resolve(workspaceRoot, 'frontend/public/images/ai-words')
  if (!existsSync(aiImageDirectory)) return new Map()
  const urls = new Map<string, string>()
  let entries: string[]
  try {
    entries = readdirSync(aiImageDirectory)
  } catch {
    return new Map()
  }
  for (const entry of entries) {
    if (!AI_IMAGE_EXTENSIONS.has(extname(entry).toLowerCase())) continue
    const localFile = resolve(aiImageDirectory, entry)
    try {
      const stats = statSync(localFile)
      if (!stats.isFile() || stats.size === 0) continue
      if (!hasImageSignature(localFile, entry)) continue
    } catch {
      continue
    }
    const stem = basename(entry, extname(entry))
    urls.set(stem, `${AI_IMAGE_URL_PREFIX}/${entry}`)
    const sharedKey = sharedWordImageKey(stem)
    if (sharedKey !== stem && !urls.has(sharedKey)) {
      urls.set(sharedKey, `${AI_IMAGE_URL_PREFIX}/${entry}`)
    }
  }
  return urls
}

/** Reload the AI image directory only when its mtime changes so batch generation runs apply without restarting the API. */
export function createAiWordImageUrlLoader(workspaceRoot: string): () => ReadonlyMap<string, string> {
  const aiImageDirectory = resolve(workspaceRoot, 'frontend/public/images/ai-words')
  let cache: ReadonlyMap<string, string> = new Map()
  let mtimeMs = Number.NaN

  return () => {
    const nextMtime = existsSync(aiImageDirectory) ? statSync(aiImageDirectory).mtimeMs : -1
    if (nextMtime !== mtimeMs) {
      cache = loadAiWordImageUrls(workspaceRoot)
      mtimeMs = nextMtime
    }
    return cache
  }
}
