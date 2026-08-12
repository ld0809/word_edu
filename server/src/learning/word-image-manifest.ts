import { closeSync, existsSync, openSync, readFileSync, readSync, statSync } from 'node:fs'
import { relative, resolve } from 'node:path'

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
