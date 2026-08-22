#!/usr/bin/env node
/**
 * 构建期 SEO 静态化脚本：
 *  1. 以 dist/index.html 为模板，为每个词条生成 dist/words/<id>/index.html（含 title/description/og/JSON-LD）
 *  2. 生成 dist/sitemap.xml（首页 + /words + 全部词条页）
 *  3. 生成 dist/robots.txt
 *
 * 用法：npm run build:seo [-- --base-url https://word.vipke888.com]
 * 前置：npm run build 已产出 dist/index.html
 */
import { mkdirSync, readFileSync, writeFileSync, statSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import process from 'node:process'
import Database from 'better-sqlite3'

const PROJECT_ROOT = resolve(new URL('..', import.meta.url).pathname)
const DIST_DIR = join(PROJECT_ROOT, 'dist')
const TEMPLATE_PATH = join(DIST_DIR, 'index.html')
const DEFAULT_VOCABULARY_DB = join(PROJECT_ROOT, 'db', 'pep_senior_high_english.sqlite')
const SITE_NAME = '知词'

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;')
}

/** 提取词目里的纯字母前缀做 URL 展示无碍；词 ID 本身已 URL 安全。 */
function wordUrl(baseUrl, wordId) {
  return `${baseUrl}/words/${encodeURIComponent(wordId)}`
}

function parseArgs() {
  const args = process.argv.slice(2)
  const baseUrlIndex = args.indexOf('--base-url')
  const baseUrl =
    baseUrlIndex >= 0 && args[baseUrlIndex + 1]
      ? args[baseUrlIndex + 1].replace(/\/+$/, '')
      : process.env.SITE_BASE_URL?.replace(/\/+$/, '') || 'https://word.vipke888.com'
  const dbIndex = args.indexOf('--db')
  // 优先级：--db 参数 > VOCABULARY_DB_PATH 环境变量（生产 .env）> 本地默认路径
  const vocabularyDbPath =
    dbIndex >= 0 && args[dbIndex + 1]
      ? args[dbIndex + 1]
      : process.env.VOCABULARY_DB_PATH?.trim() || DEFAULT_VOCABULARY_DB
  return { baseUrl, vocabularyDbPath }
}

function loadWords(vocabularyDbPath) {
  const db = new Database(vocabularyDbPath, { readonly: true })
  try {
    return db
      .prepare(
        `SELECT w.id, w.lemma,
                (SELECT p.ipa FROM pronunciations p
                 WHERE p.entry_id = w.id AND p.ipa IS NOT NULL AND trim(p.ipa) <> ''
                 ORDER BY CASE p.variant WHEN 'US' THEN 0 WHEN 'UK' THEN 1 ELSE 2 END, p.id LIMIT 1) AS ipa,
                (SELECT s.part_of_speech FROM word_senses s
                 WHERE s.entry_id = w.id AND s.verification_status IN ('reviewed', 'pending')
                 ORDER BY s.id LIMIT 1) AS part_of_speech,
                (SELECT s.definition_zh FROM word_senses s
                 WHERE s.entry_id = w.id AND s.verification_status IN ('reviewed', 'pending')
                 ORDER BY s.id LIMIT 1) AS definition_zh,
                (SELECT t.title FROM textbooks t WHERE t.id = w.textbook_id) AS textbook_title
         FROM word_entries w
         ORDER BY w.lemma COLLATE NOCASE`,
      )
      .all()
  } finally {
    db.close()
  }
}

function buildWordHead(word, baseUrl) {
  const ipaSuffix = word.ipa ? `（${word.ipa}）` : ''
  const definition = word.definition_zh || '高中英语词汇'
  const posPrefix = word.part_of_speech ? `${word.part_of_speech} ` : ''
  const title = `${word.lemma}是什么意思 ${posPrefix}${definition} · ${SITE_NAME}`
  const description = `${word.lemma}${ipaSuffix}：${definition}。人教版高中英语${word.textbook_title || ''}词汇，含释义、音标、例句与构词拆解，注册即可开始间隔重复学习。`
  const url = wordUrl(baseUrl, word.id)
  return { title, description, url }
}

function buildWordHtml(template, word, baseUrl) {
  const { title, description, url } = buildWordHead(word, baseUrl)
  const canonical = `<link rel="canonical" href="${escapeHtml(url)}" />`
  const ogTags = [
    `<meta property="og:title" content="${escapeHtml(title)}" />`,
    `<meta property="og:description" content="${escapeHtml(description)}" />`,
    `<meta property="og:type" content="article" />`,
    `<meta property="og:url" content="${escapeHtml(url)}" />`,
    `<meta property="og:site_name" content="${SITE_NAME}" />`,
  ].join('\n    ')
  const jsonLd = `<script type="application/ld+json">${JSON.stringify({
    '@context': 'https://schema.org',
    '@type': 'DefinedTerm',
    name: word.lemma,
    description: word.definition_zh || undefined,
    inLanguage: 'en',
    url,
  })}</script>`

  return template
    .replace(/<title>.*?<\/title>/, `<title>${escapeHtml(title)}</title>`)
    .replace(
      /<meta\s+name="description"\s+content="[^"]*"\s*\/?>/s,
      `<meta name="description" content="${escapeHtml(description)}" />`,
    )
    .replace(
      /<link rel="icon"([^>]*?)\s*\/?>/,
      `${canonical}\n    <link rel="icon"$1 />`,
    )
    .replace(
      /<meta\s+property="og:title"[^>]*\/?>\s*<meta\s+property="og:description"[^>]*\/?>\s*<meta\s+property="og:type"[^>]*\/?>\s*<meta\s+property="og:site_name"[^>]*\/?>/s,
      ogTags,
    )
    .replace(
      /<\/head>/,
      `    ${jsonLd}\n  </head>`,
    )
}

function generateSitemap(words, baseUrl) {
  const today = new Date().toISOString().slice(0, 10)
  const lines = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    `  <url><loc>${baseUrl}/</loc><lastmod>${today}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>`,
    `  <url><loc>${baseUrl}/words</loc><lastmod>${today}</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>`,
  ]
  for (const word of words) {
    lines.push(
      `  <url><loc>${escapeHtml(wordUrl(baseUrl, word.id))}</loc><lastmod>${today}</lastmod><priority>0.6</priority></url>`,
    )
  }
  lines.push('</urlset>')
  return `${lines.join('\n')}\n`
}

function generateRobots(baseUrl) {
  return [
    'User-agent: *',
    'Allow: /',
    'Disallow: /api/',
    'Disallow: /admin/',
    'Disallow: /learn',
    'Disallow: /onboarding',
    `Sitemap: ${baseUrl}/sitemap.xml`,
    '',
  ].join('\n')
}

function main() {
  const { baseUrl, vocabularyDbPath } = parseArgs()
  if (!existsSync(TEMPLATE_PATH)) {
    console.error(`[seo] 未找到构建产物 ${TEMPLATE_PATH}，请先运行 npm run build`)
    process.exit(1)
  }
  if (!existsSync(vocabularyDbPath)) {
    console.error(`[seo] 未找到词库 ${vocabularyDbPath}`)
    process.exit(1)
  }
  const template = readFileSync(TEMPLATE_PATH, 'utf8')
  const words = loadWords(vocabularyDbPath)
  if (words.length === 0) {
    console.error('[seo] 词库为空，跳过生成')
    process.exit(1)
  }

  const wordsDir = join(DIST_DIR, 'words')
  let written = 0
  const batch = 200
  for (let index = 0; index < words.length; index += batch) {
    for (const word of words.slice(index, index + batch)) {
      const dir = join(wordsDir, word.id)
      mkdirSync(dir, { recursive: true })
      writeFileSync(join(dir, 'index.html'), buildWordHtml(template, word, baseUrl))
      written += 1
    }
  }

  writeFileSync(join(DIST_DIR, 'sitemap.xml'), generateSitemap(words, baseUrl))
  writeFileSync(join(DIST_DIR, 'robots.txt'), generateRobots(baseUrl))

  const stats = statSync(join(DIST_DIR, 'sitemap.xml'))
  console.log(
    `[seo] 生成 ${written} 个词条静态页 + sitemap.xml（${Math.round(stats.size / 1024)} KB）+ robots.txt，base URL: ${baseUrl}`,
  )
}

main()
