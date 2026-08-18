import {
  closeSync,
  existsSync,
  mkdirSync,
  openSync,
  readFileSync,
  readSync,
  readdirSync,
  rmSync,
  statSync,
  writeFileSync,
} from 'node:fs'
import { dirname, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import Database from 'better-sqlite3'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const databaseArgument = process.argv.find((argument) => argument.startsWith('--db='))
const databasePath = resolve(
  projectRoot,
  databaseArgument ? databaseArgument.slice('--db='.length) : 'db/pep_senior_high_english.sqlite',
)
const semanticSamplesPath = resolve(projectRoot, 'data/semantic-image-samples.json')
const manifestPath = resolve(projectRoot, 'data/word-image-manifest.json')
const imageDirectory = resolve(projectRoot, 'frontend/public/images/network')
const checkOnly = process.argv.includes('--check')
const replaceExisting = process.argv.includes('--replace')
const requireComplete = process.argv.includes('--require-complete')
const limitArgument = process.argv.find((argument) => argument.startsWith('--limit='))
const startArgument = process.argv.find((argument) => argument.startsWith('--start='))
const wordArgument = process.argv.find((argument) => argument.startsWith('--word='))
const requestedLimit = limitArgument ? Number(limitArgument.slice('--limit='.length)) : undefined
const requestedStart = startArgument ? Number(startArgument.slice('--start='.length)) : 0
const requestedWordFilter = wordArgument
  ? wordArgument
      .slice('--word='.length)
      .split(',')
      .map((value) => value.trim().toLowerCase())
      .filter(Boolean)
  : []
const loremFlickrUrl = 'https://loremflickr.com'
const wikimediaApiUrl = 'https://commons.wikimedia.org/w/api.php'
const bingImagesUrl = 'https://www.bing.com/images/search'
const requestDelayMs = 120
const captureConcurrency = 2
const requestTimeoutMs = 8_000
const maxCandidatesPerProvider = 3
const minAcceptableScore = 1.5
const allowedMimeTypes = new Map([
  ['image/jpeg', '.jpg'],
  ['image/png', '.png'],
  ['image/webp', '.webp'],
])
const ignoredQueryWords = new Set([
  'a', 'an', 'and', 'as', 'at', 'be', 'for', 'from', 'in', 'of', 'on', 'or', 'the', 'to', 'with',
])
const lowSignalTokens = new Set([
  'jpg', 'jpeg', 'png', 'webp', 'svg', 'photo', 'image', 'picture', 'file', 'img', 'dsc',
  'stock', 'getty', 'alamy', 'shutterstock', 'istock', 'copyright', 'unknown',
])
const blockedUrlFragments = [
  'istockphoto.com',
  'shutterstock.com',
  'gettyimages.',
  'alamy.com',
  'dreamstime.com',
  'depositphotos.com',
  '123rf.com',
  'adobe.com/stock',
  'stock.adobe.com',
  'adobestock',
  'ftcdn.net',
  'watermark',
  'vecteezy.com',
  'vectorstock.com',
  'freepik.com',
]
const providerPreference = {
  'Wikimedia Commons': 1.4,
  'Bing Images': 0.8,
  'Flickr via LoremFlickr': 0.2,
}
const queryOverrides = {
  actually: 'person nodding yes conversation classroom',
  addict: 'drug recovery support',
  addicted: 'student smartphone addiction',
  'addicted to': 'student smartphone addiction',
  adult: 'office worker adult',
  advance: 'technology progress development',
  advanced: 'modern technology laboratory',
  apply: 'student job application form',
  arrangement: 'meeting schedule calendar planning',
  attract: 'shop window customers',
  'be attracted to': 'student interested in art',
  'be responsible for': 'student responsibility classroom',
  behaviour: 'students classroom good behavior',
  challenge: 'mountain climbing challenge',
  'clean up': 'volunteers cleaning park',
  comment: 'people writing online comments',
  confuse: 'student confused lesson',
  confused: 'confused student classroom',
  confusing: 'student confusing instructions',
  contact: 'business handshake meeting people',
  content: 'book table of contents pages',
  credit: 'credit card payment purchase',
  editor: 'newspaper editor office',
  expert: 'scientist laboratory',
  extra: 'bonus extra gift package',
  'extra-curricular': 'school club students',
  fluent: 'student speaking English',
  focus: 'student concentrating on laptop',
  'focus on': 'student concentrating on laptop',
  freshman: 'first year university students',
  generation: 'three generations family portrait',
  graduate: 'university graduation student',
  greenhouse: 'greenhouse plants',
  improve: 'athlete training improvement progress',
  literature: 'books library literature',
  'make up': 'pie chart parts composition whole',
  movement: 'people moving exercise',
  obviously: 'clear road sign obvious direction',
  plate: 'food on plate',
  prefer: 'person choosing between two options',
  quit: 'runner stopping race',
  recommend: 'teacher recommending book',
  responsibility: 'student responsibility',
  responsible: 'student responsibility',
  schedule: 'student calendar schedule',
  'sign up (for sth)': 'student registration form',
  solution: 'puzzle pieces solution answer',
  suitable: 'person trying on fitting clothes',
  'suitable for': 'person trying on fitting clothes',
  survival: 'wilderness survival camping',
  teenage: 'teenage students',
  teenager: 'teenage student portrait',
  title: 'book cover title page',
  topic: 'classroom discussion students talking',
  volunteer: 'community volunteers helping',
  youth: 'young people students',
  'a.m.': 'morning sunrise',
  'as if': 'actor dramatic pretending as if',
  'BCE': 'ancient history timeline',
  'BC': 'British Columbia landscape',
  'CE': 'common era history timeline',
  'Chandra Theeravit': 'Thailand disaster relief',
  'Disneyland': 'Disneyland castle',
  'FIFA': 'FIFA football match',
  'in the open air': 'people outdoors park',
  'junior high school': 'junior high school students',
  'Lake Titicaca': 'Lake Titicaca Peru',
  'make a difference': 'volunteers helping community',
  'make an impression': 'student presentation classroom',
  'make it': 'runner finish line',
  'make sense': 'student aha moment understanding',
  'Machu Picchu': 'Machu Picchu Peru',
  'Neuschwanstein': 'Neuschwanstein Castle',
  'no matter where, who, what, etc.': 'people around the world',
  'other than': 'except alternative choice options',
  'p.m.': 'afternoon sunset',
  'prefer ... to ...': 'student choosing two options',
  'refer to': 'book reference',
  'relate to': 'people conversation',
  'senior high school': 'high school students classroom',
  'sign up (for sth)': 'student registration form',
  'Sri Lanka': 'Sri Lanka landscape',
  stress: 'anxious student exam stress classroom',
  'take control of': 'person steering wheel',
  'take notes': 'student taking notes',
  'the Amazon': 'Amazon rainforest river',
  'the Andes': 'Andes mountains',
  'the Eiffel Tower': 'Eiffel Tower Paris',
  'the Inca': 'Inca civilization Peru',
  'the Terracotta': 'Terracotta Army China',
  'the Uros': 'Uros people Lake Titicaca',
  'track and field': 'track and field athlete',
  'ups and downs': 'mountain trail journey',
  'what if': 'person thinking question hypothetical',
}

function parseLimit(value) {
  if (value === undefined) return undefined
  if (!Number.isInteger(value) || value <= 0) {
    throw new Error('--limit must be a positive integer.')
  }
  return value
}

function parseStart(value) {
  if (!Number.isInteger(value) || value < 0) {
    throw new Error('--start must be a non-negative integer.')
  }
  return value
}

function sleep(milliseconds) {
  return new Promise((resolveSleep) => setTimeout(resolveSleep, milliseconds))
}

function slug(value) {
  return value.trim().toLowerCase().replaceAll(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
}

function normalizeLemma(lemma) {
  return lemma
    .replace(/\([^)]*\)/g, '')
    .replace(/\.\.\./g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function normalizeSearchQuery(lemma, semanticSample) {
  if (typeof semanticSample?.searchQuery === 'string' && semanticSample.searchQuery.trim() !== '') {
    return semanticSample.searchQuery.trim()
  }
  if (queryOverrides[lemma]) return queryOverrides[lemma]
  return normalizeLemma(lemma)
}

function searchTokens(query) {
  return [...new Set(
    query
      .toLowerCase()
      .split(/[^a-z0-9]+/)
      .filter((token) => token.length > 2 && !ignoredQueryWords.has(token) && !lowSignalTokens.has(token)),
  )]
}

function textTokens(...values) {
  return searchTokens(values.filter((value) => typeof value === 'string').join(' '))
}

function isBlockedUrl(url) {
  const lower = String(url ?? '').toLowerCase()
  return blockedUrlFragments.some((fragment) => lower.includes(fragment))
}

function scoreCandidate(candidate, query) {
  const queryTokens = searchTokens(query)
  if (queryTokens.length === 0) return 0
  const haystack = textTokens(
    candidate.source?.title,
    candidate.tags,
    candidate.description,
    candidate.imageUrl,
    candidate.source?.pageUrl,
  )
  const haystackSet = new Set(haystack)
  let overlap = 0
  for (const token of queryTokens) {
    if (haystackSet.has(token)) overlap += 1
  }
  const coverage = overlap / queryTokens.length
  let score = coverage * 4
  score += providerPreference[candidate.source?.provider] ?? 0
  if (typeof candidate.source?.license === 'string' && !candidate.source.license.includes('Unknown')) {
    score += 0.6
  }
  if (typeof candidate.source?.creator === 'string' && !candidate.source.creator.includes('Unknown')) {
    score += 0.3
  }
  if (isBlockedUrl(candidate.imageUrl) || isBlockedUrl(candidate.source?.pageUrl)) {
    score -= 5
  }
  // LoremFlickr reuses the query as the title, so text overlap is fake — keep it as last resort.
  if (candidate.source?.provider === 'Flickr via LoremFlickr') {
    score = Math.min(score, 1.2)
  }
  return score
}

function pickBestCandidate(candidates, query) {
  const ranked = candidates
    .filter(Boolean)
    .map((candidate) => ({ candidate, score: scoreCandidate(candidate, query) }))
    .filter((entry) => entry.score >= minAcceptableScore || entry.candidate.source?.provider === 'Flickr via LoremFlickr')
    .sort((left, right) => right.score - left.score || (providerPreference[right.candidate.source?.provider] ?? 0) - (providerPreference[left.candidate.source?.provider] ?? 0))
  if (ranked.length === 0) return undefined
  // Prefer any non-Flickr candidate above the threshold; otherwise keep the best available fallback.
  const preferred = ranked.find((entry) => entry.candidate.source?.provider !== 'Flickr via LoremFlickr' && entry.score >= minAcceptableScore)
  return (preferred ?? ranked[0])?.candidate
}

async function fetchWithRetry(url, options = {}, maxAttempts = 3) {
  let lastError
  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), requestTimeoutMs)
    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal,
        headers: {
          'User-Agent': 'gaozhong-english-vocabulary-mvp/0.1 (local study project)',
          ...(options.headers ?? {}),
        },
      })
      if (response.ok) return response
      lastError = new Error(`HTTP ${response.status} from ${url}`)
      if (response.status !== 429 && response.status < 500) break
      const retryAfterSeconds = Number(response.headers.get('retry-after'))
      const retryDelay = Number.isFinite(retryAfterSeconds) && retryAfterSeconds > 0
        ? retryAfterSeconds * 1_000
        : 3_000 * (attempt + 1)
      if (attempt < maxAttempts - 1) await sleep(retryDelay)
      continue
    } catch (error) {
      lastError = error
    } finally {
      clearTimeout(timeout)
    }
    if (attempt < maxAttempts - 1) await sleep(3_000 * (attempt + 1))
  }
  throw lastError
}

async function readResponseBytes(response) {
  let timeout
  try {
    return await Promise.race([
      response.arrayBuffer(),
      new Promise((_, reject) => {
        timeout = setTimeout(() => {
          // cancel() may reject if the body is already locked/consumed; swallow
          // the rejection instead of turning it into an unhandled-rejection
          // crash that kills the whole capture run.
          try {
            response.body?.cancel().catch(() => {})
          } catch {
            // cancel() threw synchronously; ignore.
          }
          reject(new Error(`Response body exceeded ${requestTimeoutMs}ms.`))
        }, requestTimeoutMs)
      }),
    ])
  } finally {
    clearTimeout(timeout)
  }
}

function flickrPhotoId(imageUrl) {
  return imageUrl.match(/\/(?:\d+)_([0-9]+)_[a-z0-9]+_/i)?.[1] ?? null
}

function hasImageSignature(bytes, mimeType) {
  if (mimeType === 'image/jpeg') {
    return bytes.length >= 3 && bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff
  }
  if (mimeType === 'image/png') {
    return bytes.length >= 8 && bytes.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))
  }
  return mimeType === 'image/webp' &&
    bytes.length >= 12 &&
    bytes.subarray(0, 4).equals(Buffer.from('RIFF')) &&
    bytes.subarray(8, 12).equals(Buffer.from('WEBP'))
}

function hasCachedImageSignature(imagePath) {
  const extension = imagePath.slice(imagePath.lastIndexOf('.')).toLowerCase()
  const mimeType = extension === '.jpg' ? 'image/jpeg' : extension === '.png' ? 'image/png' : extension === '.webp' ? 'image/webp' : ''
  if (!mimeType) return false
  const descriptor = openSync(imagePath, 'r')
  try {
    const header = Buffer.alloc(12)
    const bytesRead = readSync(descriptor, header, 0, header.length, 0)
    return hasImageSignature(header.subarray(0, bytesRead), mimeType)
  } finally {
    closeSync(descriptor)
  }
}

async function searchFlickr(query) {
  const tags = searchTokens(query)
  if (tags.length === 0) return []
  const candidates = []
  // LoremFlickr is random per request; one sample is enough as last-resort fallback.
  for (let attempt = 0; attempt < 1; attempt += 1) {
    let imageResponse
    try {
      imageResponse = await fetchWithRetry(`${loremFlickrUrl}/960/640/${tags.join(',')}`, {}, 1)
    } catch {
      continue
    }
    const imageUrl = imageResponse.url
    const mimeType = imageResponse.headers.get('content-type')?.split(';')[0].toLowerCase() ?? ''
    const bytes = Buffer.from(await readResponseBytes(imageResponse))
    if (imageUrl.includes('defaultImage') || !allowedMimeTypes.has(mimeType) || !hasImageSignature(bytes, mimeType)) {
      continue
    }
    const photoId = flickrPhotoId(imageUrl)
    if (!photoId) continue
    if (candidates.some((candidate) => candidate.imageUrl === imageUrl)) continue
    const source = {
      provider: 'Flickr via LoremFlickr',
      title: query,
      pageUrl: `https://www.flickr.com/photo.gne?id=${photoId}`,
      creator: 'Unknown - pending review',
      license: 'Unknown - pending review',
      licenseUrl: null,
    }
    candidates.push({
      title: source.title,
      description: '',
      tags: tags.join(' '),
      imageUrl,
      thumbnailUrl: imageUrl,
      bytes,
      mimeType,
      source,
    })
  }
  return candidates
}

async function downloadExternalCandidate({ imageUrl, thumbnailUrl = imageUrl, source, tags = '', description = '' }) {
  if (isBlockedUrl(imageUrl) || isBlockedUrl(source?.pageUrl)) return undefined
  const imageResponse = await fetchWithRetry(imageUrl)
  const mimeType = imageResponse.headers.get('content-type')?.split(';')[0].toLowerCase() ?? ''
  const bytes = Buffer.from(await readResponseBytes(imageResponse))
  if (!allowedMimeTypes.has(mimeType) || !hasImageSignature(bytes, mimeType)) return undefined
  return {
    imageUrl,
    thumbnailUrl,
    bytes,
    mimeType,
    tags,
    description,
    source,
  }
}

function readableMetadata(value, fallback) {
  if (typeof value !== 'string') return fallback
  const plainText = value
    .replace(/<[^>]*>/g, ' ')
    .replaceAll('&quot;', '"')
    .replaceAll('&amp;', '&')
    .replace(/\s+/g, ' ')
    .trim()
  return plainText || fallback
}

async function searchWikimedia(query) {
  const params = new URLSearchParams({
    action: 'query',
    generator: 'search',
    gsrsearch: query,
    gsrnamespace: '6',
    gsrlimit: String(maxCandidatesPerProvider),
    prop: 'imageinfo',
    iiprop: 'url|mime|extmetadata',
    iiurlwidth: '960',
    format: 'json',
    origin: '*',
  })
  const response = await fetchWithRetry(`${wikimediaApiUrl}?${params}`)
  const payload = await response.json()
  const pages = Object.values(payload?.query?.pages ?? {})
  const ranked = []
  for (const page of pages) {
    const image = page?.imageinfo?.[0]
    if (!allowedMimeTypes.has(image?.mime) || typeof image?.url !== 'string') continue
    const metadata = image.extmetadata ?? {}
    const source = {
      provider: 'Wikimedia Commons',
      title: readableMetadata(metadata.ObjectName?.value, page.title ?? query),
      pageUrl: image.descriptionurl ?? page.fullurl,
      creator: readableMetadata(metadata.Artist?.value, 'Unknown - pending review'),
      license: readableMetadata(metadata.LicenseShortName?.value, 'Unknown - pending review'),
      licenseUrl: readableMetadata(metadata.LicenseUrl?.value, ''),
    }
    if (typeof source.pageUrl !== 'string' || source.pageUrl.trim() === '') continue
    const preview = {
      imageUrl: image.thumburl ?? image.url,
      thumbnailUrl: image.thumburl ?? image.url,
      tags: searchTokens(query).join(' '),
      description: readableMetadata(metadata.ImageDescription?.value, ''),
      source,
    }
    ranked.push({ preview, score: scoreCandidate(preview, query) })
  }
  ranked.sort((left, right) => right.score - left.score)
  const candidates = []
  for (const entry of ranked.slice(0, maxCandidatesPerProvider)) {
    try {
      const candidate = await downloadExternalCandidate(entry.preview)
      if (candidate) {
        candidates.push(candidate)
        if (scoreCandidate(candidate, query) >= minAcceptableScore + 0.5) break
      }
    } catch {
      // Try the next matching Commons image rather than failing the word.
    }
  }
  return candidates
}

function decodeHtmlAttribute(value) {
  return value
    .replaceAll('&quot;', '"')
    .replaceAll('&#34;', '"')
    .replaceAll('&amp;', '&')
}

async function searchBing(query) {
  const response = await fetchWithRetry(`${bingImagesUrl}?${new URLSearchParams({ q: query, form: 'HDRSC3' })}`, {
    headers: { Accept: 'text/html' },
  })
  const html = await response.text()
  const sourceSearchUrl = `${bingImagesUrl}?${new URLSearchParams({ q: query })}`
  const seenImageUrls = new Set()
  const ranked = []
  for (const match of html.matchAll(/\bm="([^"]+)"/g)) {
    if (ranked.length >= maxCandidatesPerProvider * 2) break
    let result
    try {
      result = JSON.parse(decodeHtmlAttribute(match[1]))
    } catch {
      continue
    }
    if (typeof result?.murl !== 'string' || typeof result?.purl !== 'string' || seenImageUrls.has(result.murl)) {
      continue
    }
    if (isBlockedUrl(result.murl) || isBlockedUrl(result.purl)) continue
    seenImageUrls.add(result.murl)
    const preview = {
      imageUrl: result.murl,
      thumbnailUrl: result.turl ?? result.murl,
      tags: searchTokens(query).join(' '),
      description: typeof result.t === 'string' ? result.t : '',
      source: {
        provider: 'Bing Images',
        title: typeof result.t === 'string' ? result.t : query,
        pageUrl: result.purl || sourceSearchUrl,
        creator: 'Unknown - pending review',
        license: 'Unknown - pending review',
        licenseUrl: null,
      },
    }
    ranked.push({ preview, score: scoreCandidate(preview, query) })
  }
  ranked.sort((left, right) => right.score - left.score)
  const candidates = []
  for (const entry of ranked.slice(0, maxCandidatesPerProvider)) {
    try {
      const candidate = await downloadExternalCandidate(entry.preview)
      if (candidate) {
        candidates.push(candidate)
        if (scoreCandidate(candidate, query) >= minAcceptableScore + 0.5) break
      }
    } catch {
      // Search results regularly include unavailable originals; continue to another result.
    }
  }
  return candidates
}

async function searchInternet(query) {
  // Prefer providers with real metadata and multi-result ranking. LoremFlickr is last-resort only.
  const providers = [searchWikimedia, searchBing, searchFlickr]
  const allCandidates = []
  for (const search of providers) {
    try {
      const candidates = await search(query)
      allCandidates.push(...candidates)
      const bestSoFar = pickBestCandidate(allCandidates, query)
      // Stop early once we have a non-Flickr candidate that is clearly good enough.
      if (
        bestSoFar &&
        bestSoFar.source?.provider !== 'Flickr via LoremFlickr' &&
        scoreCandidate(bestSoFar, query) >= minAcceptableScore + 0.5
      ) {
        return bestSoFar
      }
    } catch {
      // A provider outage must not stop the following provider from handling this word.
    }
  }
  return pickBestCandidate(allCandidates, query)
}

function sourceFromCandidate(candidate) {
  return {
    provider: candidate.source.provider,
    title: candidate.source.title,
    pageUrl: candidate.source.pageUrl,
    originalUrl: candidate.imageUrl,
    thumbnailUrl: candidate.thumbnailUrl,
    creator: candidate.source.creator,
    license: candidate.source.license,
    licenseUrl: candidate.source.licenseUrl,
    attribution: candidate.source.creator,
  }
}

function existingManifest() {
  if (!existsSync(manifestPath)) {
    return {
      schemaVersion: 1,
      provider: 'Wikimedia Commons, Bing Images, and Flickr via LoremFlickr',
      entries: [],
    }
  }
  const value = JSON.parse(readFileSync(manifestPath, 'utf8'))
  if (!Array.isArray(value?.entries)) {
    throw new Error('Existing word-image manifest has no entries array.')
  }
  return value
}

function matchesWordFilter(word) {
  if (requestedWordFilter.length === 0) return true
  const lemma = word.lemma.trim().toLowerCase()
  const id = word.id.trim().toLowerCase()
  return requestedWordFilter.some((filter) => {
    if (filter === lemma || filter === id) return true
    // Allow short lemma/slug filters without matching longer sibling ids (advance vs advanced).
    if (filter.includes('-') || filter.includes(' ')) return false
    return id.endsWith(`-${filter}`)
  })
}

function localImagePath(entry) {
  if (typeof entry?.localPath !== 'string' || !entry.localPath.startsWith('/images/network/')) return null
  const candidate = resolve(projectRoot, 'frontend/public', `.${entry.localPath}`)
  const contained = relative(imageDirectory, candidate)
  if (contained.startsWith('..') || resolve(imageDirectory, contained) !== candidate) return null
  return candidate
}

function isCachedEntryValid(entry) {
  const imagePath = localImagePath(entry)
  return imagePath !== null &&
    existsSync(imagePath) &&
    statSync(imagePath).size > 0 &&
    hasCachedImageSignature(imagePath)
}

function removeCachedWordImages(wordId) {
  for (const extension of allowedMimeTypes.values()) {
    const candidatePath = resolve(imageDirectory, `${slug(wordId)}${extension}`)
    if (existsSync(candidatePath)) rmSync(candidatePath)
  }
}

function pruneUnreferencedImages(entries) {
  if (!existsSync(imageDirectory)) return []
  const referenced = new Set(entries.map((entry) => entry.localPath?.split('/').at(-1)))
  const removableExtensions = new Set(allowedMimeTypes.values())
  const removed = []
  for (const filename of readdirSync(imageDirectory)) {
    const extension = filename.slice(filename.lastIndexOf('.'))
    if (!removableExtensions.has(extension) || referenced.has(filename)) continue
    rmSync(resolve(imageDirectory, filename))
    removed.push(filename)
  }
  return removed
}

async function downloadCandidate(candidate, wordId) {
  const extension = allowedMimeTypes.get(candidate.mimeType)
  if (!extension) {
    throw new Error(`Unsupported thumbnail type ${candidate.mimeType || 'unknown'}.`)
  }
  const bytes = candidate.bytes
  if (bytes.length === 0 || bytes.length > 6_000_000 || !hasImageSignature(bytes, candidate.mimeType)) {
    throw new Error(`Thumbnail size ${bytes.length} is outside the accepted range.`)
  }
  mkdirSync(imageDirectory, { recursive: true })
  const filename = `${slug(wordId)}${extension}`
  const outputPath = resolve(imageDirectory, filename)
  for (const candidatePath of [
    resolve(imageDirectory, `${slug(wordId)}.jpg`),
    resolve(imageDirectory, `${slug(wordId)}.png`),
    resolve(imageDirectory, `${slug(wordId)}.webp`),
  ]) {
    if (candidatePath !== outputPath && existsSync(candidatePath)) rmSync(candidatePath)
  }
  writeFileSync(outputPath, bytes)
  return `/images/network/${filename}`
}

function validateManifest(words, manifest) {
  const knownWordIds = new Set(words.map((word) => word.id))
  const seenWordIds = new Set()
  const errors = []
  for (const entry of manifest.entries ?? []) {
    if (typeof entry?.wordId !== 'string' || !knownWordIds.has(entry.wordId)) {
      errors.push(`Unknown word ID: ${String(entry?.wordId)}`)
      continue
    }
    if (seenWordIds.has(entry.wordId)) errors.push(`Duplicate word ID: ${entry.wordId}`)
    seenWordIds.add(entry.wordId)
    if (!isCachedEntryValid(entry)) errors.push(`Missing local image: ${entry.wordId}`)
    for (const field of ['query', 'lemma', 'status']) {
      if (typeof entry[field] !== 'string' || entry[field].trim() === '') {
        errors.push(`Missing ${field}: ${entry.wordId}`)
      }
    }
    for (const field of ['provider', 'title', 'pageUrl', 'originalUrl', 'thumbnailUrl', 'creator', 'license']) {
      if (typeof entry.source?.[field] !== 'string' || entry.source[field].trim() === '') {
        errors.push(`Missing source.${field}: ${entry.wordId}`)
      }
    }
  }
  return {
    errors,
    captured: seenWordIds.size,
    uncaptured: words.filter((word) => !seenWordIds.has(word.id)).map((word) => word.id),
  }
}

const database = new Database(databasePath, { readonly: true })
const words = database
  .prepare(`SELECT w.id, w.lemma, COALESCE(group_concat(s.definition_zh, '；'), '') AS definitions
    FROM word_entries w
    LEFT JOIN word_senses s ON s.entry_id = w.id
    GROUP BY w.id, w.lemma
    ORDER BY w.id`)
  .all()
database.close()

const semanticSamples = JSON.parse(readFileSync(semanticSamplesPath, 'utf8'))
const semanticByWordId = new Map(semanticSamples.map((sample) => [sample.wordId, sample]))
const limit = parseLimit(requestedLimit)
const start = parseStart(requestedStart)
const manifest = existingManifest()
const existingByWordId = new Map(manifest.entries.map((entry) => [entry.wordId, entry]))

if (checkOnly) {
  const result = validateManifest(words, manifest)
  console.log(JSON.stringify({
    mode: 'check',
    entries: words.length,
    captured: result.captured,
    uncapturedCount: result.uncaptured.length,
    uncapturedSample: result.uncaptured.slice(0, 20),
    errors: result.errors,
  }, null, 2))
  if (result.errors.length > 0) process.exitCode = 1
  if (requireComplete && result.uncaptured.length > 0) process.exitCode = 1
} else {
  const nextEntries = []
  const failures = []
  const filteredWords = words.filter(matchesWordFilter)
  if (requestedWordFilter.length > 0 && filteredWords.length === 0) {
    throw new Error(`No words matched --word=${requestedWordFilter.join(',')}`)
  }
  const selection = limit === undefined
    ? filteredWords.slice(start)
    : filteredWords.slice(start, start + limit)
  async function captureWord(word) {
    const existing = existingByWordId.get(word.id)
    if (!replaceExisting && existing && isCachedEntryValid(existing)) {
      return { entry: existing }
    }

    const query = normalizeSearchQuery(word.lemma, semanticByWordId.get(word.id))
    try {
      const candidate = await searchInternet(query)
      if (!candidate) throw new Error('No suitable bitmap result from Wikimedia Commons, Bing Images, or Flickr.')
      const localPath = await downloadCandidate(candidate, word.id)
      return {
        entry: {
          wordId: word.id,
          lemma: word.lemma,
          query,
          localPath,
          status: 'pending_review',
          source: sourceFromCandidate(candidate),
        },
      }
    } catch (error) {
      // Keep the previous valid image only when we are not forcing a replace.
      if (!replaceExisting && existing && isCachedEntryValid(existing)) {
        return { entry: existing }
      }
      removeCachedWordImages(word.id)
      return { failure: { wordId: word.id, lemma: word.lemma, query, reason: error.message } }
    }
  }

  for (let offset = 0; offset < selection.length; offset += captureConcurrency) {
    const batch = selection.slice(offset, offset + captureConcurrency)
    const results = await Promise.all(batch.map(captureWord))
    for (const result of results) {
      if (result.entry) nextEntries.push(result.entry)
      if (result.failure) failures.push(result.failure)
    }
    const processed = Math.min(offset + batch.length, selection.length)
    if (processed % 25 < captureConcurrency || processed === selection.length) {
      console.error(`Captured image search results for ${processed}/${selection.length} words.`)
    }
    if (processed < selection.length) await sleep(requestDelayMs)
  }

  const selectedWordIds = new Set(selection.map((word) => word.id))
  const retainedEntries = words
    .filter((word) => !selectedWordIds.has(word.id))
    .map((word) => existingByWordId.get(word.id))
    .filter((entry) => entry && isCachedEntryValid(entry))
  const entries = [...nextEntries, ...retainedEntries].sort((left, right) => left.wordId.localeCompare(right.wordId))
  const pruned = pruneUnreferencedImages(entries)
  const nextManifest = {
    schemaVersion: 1,
    provider: 'Wikimedia Commons, Bing Images, and Flickr via LoremFlickr',
    generatedAt: new Date().toISOString(),
    entries,
  }
  writeFileSync(manifestPath, `${JSON.stringify(nextManifest, null, 2)}\n`, 'utf8')
  const result = validateManifest(words, nextManifest)
  console.log(JSON.stringify({
    mode: 'capture',
    requested: selection.length,
    entries: words.length,
    captured: result.captured,
    uncapturedCount: result.uncaptured.length,
    uncapturedSample: result.uncaptured.slice(0, 20),
    failureCount: failures.length,
    failures: failures.slice(0, 20),
    pruned,
    errors: result.errors,
  }, null, 2))
  if (result.errors.length > 0) process.exitCode = 1
}
