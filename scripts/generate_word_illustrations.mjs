import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import Database from 'better-sqlite3'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import * as lucideIcons from 'lucide-react'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const databaseArgument = process.argv.find((argument) => argument.startsWith('--db='))
const databasePath = resolve(
  projectRoot,
  databaseArgument ? databaseArgument.slice('--db='.length) : 'db/pep_senior_high_english.sqlite',
)
const outputDirectory = resolve(projectRoot, 'frontend/public/images/words')
const semanticSamplesPath = resolve(projectRoot, 'data/semantic-image-samples.json')
const checkOnly = process.argv.includes('--check')
const semanticSamples = JSON.parse(readFileSync(semanticSamplesPath, 'utf8'))
const minimumSemanticSampleCount = 30
const semanticSampleFields = ['wordId', 'scene', 'primaryIcon', 'secondaryIcon']

if (!Array.isArray(semanticSamples)) {
  throw new Error('Semantic image samples must be an array.')
}
if (semanticSamples.length < minimumSemanticSampleCount) {
  throw new Error(`Semantic image samples must contain at least ${minimumSemanticSampleCount} items.`)
}
for (const [index, sample] of semanticSamples.entries()) {
  if (sample == null || typeof sample !== 'object' || Array.isArray(sample)) {
    throw new Error(`Semantic image sample ${index + 1} must be an object.`)
  }
  for (const field of semanticSampleFields) {
    if (typeof sample[field] !== 'string' || sample[field].trim() === '') {
      throw new Error(`Semantic image sample ${index + 1} requires a non-empty ${field}.`)
    }
  }
}

const categoryRules = [
  ['nature', /mountain|lake|island|forest|volcan|river|desert|nature|earth|landscape|自然|湖|岛|山|森林|河|沙漠/],
  ['travel', /travel|adventure|destination|accommodation|flight|transport|hike|journey|tour|check in|check out|passport|旅行|冒险|目的地|住处|航班|交通|远足/],
  ['sport', /sport|athlete|badminton|boxing|champion|championship|football|fifa|marathon|ski|fitness|gym|运动|运动员|羽毛球|拳击|冠军|足球|马拉松|滑雪|健身/],
  ['study', /school|campus|student|learn|study|book|context|content|concentrate|education|exam|课堂|校园|学生|学习|书|语境|内容|集中|教育/],
  ['building', /architect|architecture|apartment|brick|building|castle|civilisation|company|office|ruin|shelter|建筑|公寓|砖|城堡|文明|公司|办公室|废墟|住所/],
  ['food', /plate|cook|food|fruit|meal|taste|drink|restaurant|食物|盘|烹饪|水果|餐|味道|饮料|餐厅/],
  ['people', /adult|audience|captain|character|guy|male|senior|survivor|teenage|woman|people|人|观众|队长|角色|成年|男性|幸存|青少年/],
  ['language', /arabic|chinese|danish|english|korean|spanish|language|word|calligraphy|comment|debate|speech|语言|书法|评论|辩论|演讲/],
  ['art', /ballet|classic|culture|design|disney|museum|music|painting|photograph|art|芭蕾|经典|文化|设计|音乐|绘画|照片|艺术/],
  ['science', /architect|atom|biology|chemical|energy|experiment|metal|powerful|science|technology|volcanic|科学|化学|能量|实验|金属|技术/],
  ['emotion', /admire|amazed|amazing|annoy|anxious|calm|confidence|confident|curious|happy|shock|struggle|attitude|情绪|钦佩|惊奇|恼怒|焦虑|镇静|信心|自信|好奇|震惊|挣扎|态度/],
  ['time', /advance|date|early|last|later|period|semester|time|year|morning|afternoon|century|时间|日期|终于|学期|上午|世纪|年/],
  ['finance', /bank|bill|billion|borrow|card|cash|credit|dollar|money|price|借款|十亿|信用|信用卡|钱|价格/],
  ['weather', /air|breathe|climate|cloud|cold|rain|sun|weather|wind|空气|呼吸|气候|云|寒冷|雨|太阳|天气|风/],
  ['transport', /bus|car|crash|cycle|drive|ship|train|vehicle|撞车|汽车|驾驶|船|火车|车辆/],
]

const fallbackCategories = ['study', 'nature', 'travel', 'people', 'language', 'art', 'science', 'emotion']

function hashText(value) {
  let hash = 2166136261
  for (const character of value) {
    hash ^= character.codePointAt(0)
    hash = Math.imul(hash, 16777619)
  }
  return hash >>> 0
}

function escapeXml(value) {
  return value
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&apos;')
}

function slug(value) {
  return value.trim().toLowerCase().replaceAll(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
}

function categoryFor(lemma, definitions) {
  const text = `${lemma} ${definitions}`.toLowerCase()
  const matched = categoryRules.find(([, pattern]) => pattern.test(text))
  if (matched) return matched[0]
  return fallbackCategories[hashText(lemma) % fallbackCategories.length]
}

function paletteFor(id) {
  const hue = hashText(id) % 360
  return {
    background: `hsl(${hue} 38% 93%)`,
    panel: `hsl(${hue} 34% 98%)`,
    accent: `hsl(${hue} 42% 44%)`,
    accentSoft: `hsl(${hue} 38% 78%)`,
    ink: `hsl(${hue} 28% 20%)`,
  }
}

function iconFor(category, palette) {
  const { accent, accentSoft, ink } = palette
  const common = `stroke="${ink}" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"`
  switch (category) {
    case 'nature':
      return `<path d="M218 474 390 260l126 150 102-126 174 190H218Z" fill="${accentSoft}" ${common}/><circle cx="878" cy="242" r="52" fill="${accentSoft}" ${common}/><path d="M278 548c122-72 266-72 410 0M688 548c86-54 166-54 244 0" fill="none" ${common}/>`
    case 'travel':
      return `<path d="m266 446 266-116 326-96 38 42-300 160-240 104-90-30Z" fill="${accentSoft}" ${common}/><path d="m532 330-62-122 38-18 122 98M578 424l-34 116 36 10 86-120" fill="none" ${common}/><circle cx="910" cy="520" r="50" fill="${accent}" ${common}/>`
    case 'sport':
      return `<circle cx="600" cy="390" r="168" fill="${accentSoft}" ${common}/><path d="m600 222 48 112-48 56-48-56 48-112ZM432 390h120l48 56-72 84-96-88M768 390H648l-48 56 72 84 96-88" fill="none" ${common}/><path d="M600 526v80M542 606h116" fill="none" stroke="${accent}" stroke-width="22" stroke-linecap="round"/>`
    case 'study':
      return `<path d="M236 254c112-36 224-22 332 42v296c-108-64-220-78-332-42V254ZM964 254c-112-36-224-22-332 42v296c108-64 220-78 332-42V254Z" fill="${accentSoft}" ${common}/><path d="M326 344h142M326 400h182M732 344h142M692 400h182" fill="none" stroke="${accent}" stroke-width="18" stroke-linecap="round"/><path d="M514 574h172" fill="none" ${common}/>`
    case 'building':
      return `<path d="M286 570V306l314-110 314 110v264H286Z" fill="${accentSoft}" ${common}/><path d="M388 570V388h112v182M700 570V388h112v182M600 196v374" fill="none" ${common}/><path d="M354 316h56M790 316h56" fill="none" stroke="${accent}" stroke-width="18" stroke-linecap="round"/>`
    case 'food':
      return `<ellipse cx="600" cy="470" rx="280" ry="120" fill="${accentSoft}" ${common}/><ellipse cx="600" cy="442" rx="198" ry="72" fill="${palette.panel}" ${common}/><path d="M600 380c-16-112 64-170 132-126 16-76 92-66 98 4 6 66-54 118-130 150" fill="${accent}" ${common}/><path d="M600 380c-24-80-112-120-150-50-26 48 20 104 92 122" fill="none" stroke="${ink}" stroke-width="12"/>`
    case 'people':
      return `<circle cx="510" cy="292" r="74" fill="${accentSoft}" ${common}/><path d="M370 574c18-124 82-190 140-190s122 66 140 190" fill="${accentSoft}" ${common}/><path d="M690 270h184c42 0 74 32 74 74v36c0 42-32 74-74 74h-40l-54 64v-64h-90c-42 0-74-32-74-74v-36c0-42 32-74 74-74Z" fill="${palette.panel}" ${common}/><path d="M748 344h94M748 392h54" fill="none" stroke="${accent}" stroke-width="16" stroke-linecap="round"/>`
    case 'language':
      return `<path d="M258 292h276c46 0 82 36 82 82v120c0 46-36 82-82 82h-80l-62 70v-70h-134c-46 0-82-36-82-82V374c0-46 36-82 82-82Z" fill="${accentSoft}" ${common}/><path d="M666 238h276c46 0 82 36 82 82v120c0 46-36 82-82 82h-80l-62 70v-70H666c-46 0-82-36-82-82V320c0-46 36-82 82-82Z" fill="${palette.panel}" ${common}/><path d="M286 390h220M286 452h156M694 338h220M694 400h156" fill="none" stroke="${accent}" stroke-width="16" stroke-linecap="round"/>`
    case 'art':
      return `<path d="M600 218c-166 0-300 112-300 250 0 102 76 160 164 160h40c32 0 54-28 46-58-12-44 16-74 62-74h56c128 0 232-72 232-178 0-56-110-100-300-100Z" fill="${accentSoft}" ${common}/><circle cx="444" cy="354" r="24" fill="${accent}"/><circle cx="536" cy="302" r="24" fill="${accent}"/><circle cx="632" cy="306" r="24" fill="${accent}"/><circle cx="714" cy="358" r="24" fill="${accent}"/><path d="m760 500 118-118 60 60-118 118-88 28 28-88Z" fill="${palette.panel}" ${common}/>`
    case 'science':
      return `<path d="M528 212v160L392 584c-22 40 8 90 54 90h308c46 0 76-50 54-90L672 372V212" fill="${accentSoft}" ${common}/><path d="M500 212h200M456 526h288" fill="none" ${common}/><circle cx="600" cy="476" r="38" fill="${accent}" ${common}/><path d="M538 438 666 520M666 438 538 520" fill="none" stroke="${palette.panel}" stroke-width="12"/>`
    case 'emotion':
      return `<path d="M600 606 348 372c-86-80-30-222 78-222 72 0 124 48 174 104 50-56 102-104 174-104 108 0 164 142 78 222L600 606Z" fill="${accentSoft}" ${common}/><path d="M474 360c30-38 72-56 122-56M604 304c50 0 92 18 122 56" fill="none" stroke="${accent}" stroke-width="18" stroke-linecap="round"/>`
    case 'time':
      return `<circle cx="600" cy="414" r="210" fill="${accentSoft}" ${common}/><path d="M600 276v142l98 58" fill="none" stroke="${accent}" stroke-width="22" stroke-linecap="round"/><path d="M600 166v-48M810 414h48M600 662v48M390 414h-48" fill="none" ${common}/>`
    case 'finance':
      return `<rect x="282" y="274" width="636" height="300" rx="34" fill="${accentSoft}" ${common}/><circle cx="600" cy="424" r="78" fill="${palette.panel}" ${common}/><path d="M600 374v100M562 400c18-32 86-30 86 8 0 46-86 20-86 66 0 38 68 40 86 8" fill="none" stroke="${accent}" stroke-width="16" stroke-linecap="round"/><path d="M344 334h126M730 514h126" fill="none" stroke="${accent}" stroke-width="18" stroke-linecap="round"/>`
    case 'weather':
      return `<circle cx="714" cy="302" r="110" fill="${accentSoft}" ${common}/><path d="M308 520c0-76 62-138 138-138 28-82 144-100 196-20 92-30 182 38 164 132 62 0 110 42 110 94H308c0-38 0-50 0-68Z" fill="${palette.panel}" ${common}/><path d="M434 612v58M536 612v58M638 612v58" fill="none" stroke="${accent}" stroke-width="16" stroke-linecap="round"/>`
    case 'transport':
      return `<path d="M290 524V348c0-34 26-62 60-62h500c34 0 60 28 60 62v176H290Z" fill="${accentSoft}" ${common}/><path d="M354 346h492v104H354V346Z" fill="${palette.panel}" ${common}/><circle cx="428" cy="552" r="48" fill="${palette.panel}" ${common}/><circle cx="772" cy="552" r="48" fill="${palette.panel}" ${common}/><path d="M394 496h412" fill="none" ${common}/>`
    default:
      return `<circle cx="600" cy="416" r="190" fill="${accentSoft}" ${common}/><path d="M600 274v142l112 74" fill="none" stroke="${accent}" stroke-width="22" stroke-linecap="round"/><path d="m600 190 26 54 60 8-44 42 10 60-52-28-52 28 10-60-44-42 60-8 26-54Z" fill="${palette.panel}" ${common}/>`
  }
}

function semanticIcon(iconName, x, y, size, color) {
  const Icon = lucideIcons[iconName]
  if (!Icon) {
    throw new Error(`Unknown Lucide icon: ${iconName}`)
  }
  const iconSvg = renderToStaticMarkup(
    createElement(Icon, { size: 24, strokeWidth: 1.65 }),
  )
  const iconBody = iconSvg.replace(/^[^>]*>/, '').replace(/<\/svg>$/, '')
  return `<g transform="translate(${x} ${y}) scale(${size / 24})" fill="none" stroke="${color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">${iconBody}</g>`
}

function createSemanticSvg({ id, lemma }, scene) {
  const palette = paletteFor(id)
  const label = escapeXml(lemma)
  const description = escapeXml(scene.scene)
  const fontSize = lemma.length > 18 ? 34 : lemma.length > 12 ? 42 : 52
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760" role="img" aria-labelledby="title desc">
  <title id="title">${label} vocabulary scene</title>
  <desc id="desc">${description}</desc>
  <rect width="1200" height="760" rx="42" fill="${palette.background}"/>
  <circle cx="312" cy="310" r="210" fill="${palette.accentSoft}" opacity="0.65"/>
  <circle cx="890" cy="226" r="108" fill="${palette.panel}" opacity="0.92"/>
  <path d="M110 588c174-88 332-88 476 0 166 88 332 88 504 0" fill="none" stroke="${palette.accentSoft}" stroke-width="18" stroke-linecap="round"/>
  <path d="M576 376c76-54 142-50 208 10" fill="none" stroke="${palette.accent}" stroke-width="10" stroke-linecap="round" stroke-dasharray="14 18"/>
  ${semanticIcon(scene.primaryIcon, 172, 166, 290, palette.ink)}
  ${semanticIcon(scene.secondaryIcon, 754, 168, 182, palette.accent)}
  <rect x="735" y="392" width="302" height="92" rx="28" fill="${palette.panel}" stroke="${palette.accentSoft}" stroke-width="6"/>
  <path d="M786 438h198" stroke="${palette.accent}" stroke-width="12" stroke-linecap="round"/>
  <text x="92" y="102" fill="${palette.accent}" font-family="Inter, Arial, sans-serif" font-size="22" font-weight="700" letter-spacing="5">WORD IN CONTEXT</text>
  <text x="600" y="704" text-anchor="middle" fill="${palette.ink}" font-family="Inter, Arial, sans-serif" font-size="${fontSize}" font-weight="700">${label}</text>
</svg>
`
}

function createSvg({ id, lemma, definitions }) {
  const palette = paletteFor(id)
  const category = categoryFor(lemma, definitions)
  const label = escapeXml(lemma)
  const fontSize = lemma.length > 18 ? 34 : lemma.length > 12 ? 42 : 52
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760" role="img" aria-labelledby="title desc">
  <title id="title">${label} vocabulary illustration</title>
  <desc id="desc">A ${category} themed study illustration for the word ${label}</desc>
  <rect width="1200" height="760" rx="42" fill="${palette.background}"/>
  <path d="M88 126h1024M88 634h1024" stroke="${palette.accentSoft}" stroke-width="4" stroke-linecap="round"/>
  <text x="92" y="102" fill="${palette.accent}" font-family="Inter, Arial, sans-serif" font-size="22" font-weight="700" letter-spacing="5">VOCABULARY</text>
  <g transform="translate(0 8)">${iconFor(category, palette)}</g>
  <text x="600" y="704" text-anchor="middle" fill="${palette.ink}" font-family="Inter, Arial, sans-serif" font-size="${fontSize}" font-weight="700">${label}</text>
</svg>
`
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

const wordIds = new Set(words.map((word) => word.id))
const sceneIds = semanticSamples.map((scene) => scene.wordId)
const duplicateSceneIds = sceneIds.filter((id, index) => sceneIds.indexOf(id) !== index)
const missingSemanticWords = semanticSamples
  .filter((scene) => !wordIds.has(scene.wordId))
  .map((scene) => scene.wordId)
const unknownSemanticIcons = semanticSamples
  .flatMap((scene) => [scene.primaryIcon, scene.secondaryIcon])
  .filter((iconName) => !lucideIcons[iconName])
const semanticSceneByWordId = new Map(semanticSamples.map((scene) => [scene.wordId, scene]))

if (!checkOnly) mkdirSync(outputDirectory, { recursive: true })
const expectedFiles = new Set()
for (const word of words) {
  const filename = `${slug(word.id)}.svg`
  expectedFiles.add(filename)
  const outputPath = resolve(outputDirectory, filename)
  if (!checkOnly) {
    const semanticScene = semanticSceneByWordId.get(word.id)
    writeFileSync(
      outputPath,
      semanticScene ? createSemanticSvg(word, semanticScene) : createSvg(word),
      'utf8',
    )
  }
}

const existingFiles = existsSync(outputDirectory)
  ? new Set(readdirSync(outputDirectory).filter((file) => file.endsWith('.svg')))
  : new Set()
const missing = [...expectedFiles].filter((file) => !existingFiles.has(file))
const extra = [...existingFiles].filter((file) => !expectedFiles.has(file))

console.log(JSON.stringify({
  mode: checkOnly ? 'check' : 'generate',
  entries: words.length,
  expectedImages: expectedFiles.size,
  presentImages: existingFiles.size,
  semanticSamples: semanticSamples.length,
  missingSemanticWords,
  duplicateSceneIds,
  unknownSemanticIcons,
  missing,
  extra,
}, null, 2))

if (
  missing.length > 0 ||
  missingSemanticWords.length > 0 ||
  duplicateSceneIds.length > 0 ||
  unknownSemanticIcons.length > 0
) {
  process.exitCode = 1
}
