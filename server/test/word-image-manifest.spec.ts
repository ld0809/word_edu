// @vitest-environment node

import { mkdtempSync, mkdirSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import {
  createAiWordImageUrlLoader,
  createWordImageUrlLoader,
  loadAiWordImageUrls,
  loadWordImageUrls,
  sharedWordImageKey,
} from '../src/learning/word-image-manifest.js'

describe('loadWordImageUrls', () => {
  const workspaces: string[] = []

  afterEach(() => {
    while (workspaces.length > 0) rmSync(workspaces.pop()!, { recursive: true, force: true })
  })

  it('accepts local images with a matching bitmap signature and ignores spoofed files', () => {
    const workspace = mkdtempSync(join(tmpdir(), 'word-image-manifest-'))
    workspaces.push(workspace)
    const imageDirectory = join(workspace, 'frontend/public/images/network')
    mkdirSync(imageDirectory, { recursive: true })
    writeFileSync(join(imageDirectory, 'valid.jpg'), Buffer.from([0xff, 0xd8, 0xff, 0xd9]))
    writeFileSync(join(imageDirectory, 'spoofed.jpg'), Buffer.from('not a JPEG'))
    mkdirSync(join(workspace, 'data'), { recursive: true })
    writeFileSync(
      join(workspace, 'data/word-image-manifest.json'),
      JSON.stringify({
        entries: [
          { wordId: 'valid', localPath: '/images/network/valid.jpg' },
          { wordId: 'spoofed', localPath: '/images/network/spoofed.jpg' },
        ],
      }),
    )

    expect(loadWordImageUrls(workspace)).toEqual(new Map([['valid', '/images/network/valid.jpg']]))
  })

  it('reloads the manifest when its mtime changes', () => {
    const workspace = mkdtempSync(join(tmpdir(), 'word-image-manifest-reload-'))
    workspaces.push(workspace)
    const imageDirectory = join(workspace, 'frontend/public/images/network')
    mkdirSync(imageDirectory, { recursive: true })
    writeFileSync(join(imageDirectory, 'first.jpg'), Buffer.from([0xff, 0xd8, 0xff, 0xd9]))
    writeFileSync(join(imageDirectory, 'second.jpg'), Buffer.from([0xff, 0xd8, 0xff, 0xd9]))
    mkdirSync(join(workspace, 'data'), { recursive: true })
    const manifestPath = join(workspace, 'data/word-image-manifest.json')
    writeFileSync(
      manifestPath,
      JSON.stringify({
        entries: [{ wordId: 'first', localPath: '/images/network/first.jpg' }],
      }),
    )

    const load = createWordImageUrlLoader(workspace)
    expect(load()).toEqual(new Map([['first', '/images/network/first.jpg']]))

    const previousMtime = statSync(manifestPath).mtimeMs
    writeFileSync(
      manifestPath,
      JSON.stringify({
        entries: [{ wordId: 'second', localPath: '/images/network/second.jpg' }],
      }),
    )
    const nextMtime = previousMtime + 1_000
    utimesSync(manifestPath, new Date(nextMtime), new Date(nextMtime))

    expect(load()).toEqual(new Map([['second', '/images/network/second.jpg']]))
  })
})

describe('loadAiWordImageUrls', () => {
  const workspaces: string[] = []

  afterEach(() => {
    while (workspaces.length > 0) rmSync(workspaces.pop()!, { recursive: true, force: true })
  })

  it('maps word ids to AI images and ignores non-image or spoofed files', () => {
    const workspace = mkdtempSync(join(tmpdir(), 'ai-word-images-'))
    workspaces.push(workspace)
    const imageDirectory = join(workspace, 'frontend/public/images/ai-words')
    mkdirSync(imageDirectory, { recursive: true })
    writeFileSync(
      join(imageDirectory, 'word-1.png'),
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]),
    )
    writeFileSync(join(imageDirectory, 'word-2.jpg'), Buffer.from([0xff, 0xd8, 0xff, 0xd9]))
    writeFileSync(join(imageDirectory, 'word-3.png'), Buffer.from('spoofed png'))
    writeFileSync(join(imageDirectory, 'notes.txt'), Buffer.from('ignore me'))

    expect(loadAiWordImageUrls(workspace)).toEqual(
      new Map([
        ['word-1', '/images/ai-words/word-1.png'],
        ['word-2', '/images/ai-words/word-2.jpg'],
      ]),
    )
  })

  it('returns an empty map when the AI image directory is missing', () => {
    const workspace = mkdtempSync(join(tmpdir(), 'ai-word-images-missing-'))
    workspaces.push(workspace)

    expect(loadAiWordImageUrls(workspace)).toEqual(new Map())
  })

  it('registers a shared slug key so duplicates across units reuse one image', () => {
    const workspace = mkdtempSync(join(tmpdir(), 'ai-word-images-shared-'))
    workspaces.push(workspace)
    const imageDirectory = join(workspace, 'frontend/public/images/ai-words')
    mkdirSync(imageDirectory, { recursive: true })
    writeFileSync(
      join(imageDirectory, 'pep-2019-b1-unit-1-actually.png'),
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]),
    )

    expect(sharedWordImageKey('pep-2019-b3-unit-5-actually')).toBe('actually')
    expect(sharedWordImageKey('pep-2019-b1-welcome-campus')).toBe('campus')
    const urls = loadAiWordImageUrls(workspace)
    expect(urls.get('pep-2019-b1-unit-1-actually')).toBe(
      '/images/ai-words/pep-2019-b1-unit-1-actually.png',
    )
    expect(urls.get('actually')).toBe('/images/ai-words/pep-2019-b1-unit-1-actually.png')
  })

  it('reloads the AI image directory when its mtime changes', () => {
    const workspace = mkdtempSync(join(tmpdir(), 'ai-word-images-reload-'))
    workspaces.push(workspace)
    const imageDirectory = join(workspace, 'frontend/public/images/ai-words')
    mkdirSync(imageDirectory, { recursive: true })
    const firstPath = join(imageDirectory, 'first.png')
    writeFileSync(
      firstPath,
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]),
    )

    const load = createAiWordImageUrlLoader(workspace)
    expect(load()).toEqual(new Map([['first', '/images/ai-words/first.png']]))

    const secondPath = join(imageDirectory, 'second.png')
    writeFileSync(
      secondPath,
      Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00]),
    )
    const nextMtime = statSync(imageDirectory).mtimeMs + 1_000
    utimesSync(imageDirectory, new Date(nextMtime), new Date(nextMtime))

    expect(load()).toEqual(
      new Map([
        ['first', '/images/ai-words/first.png'],
        ['second', '/images/ai-words/second.png'],
      ]),
    )
  })
})
