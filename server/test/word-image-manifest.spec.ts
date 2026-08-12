// @vitest-environment node

import { mkdtempSync, mkdirSync, rmSync, statSync, utimesSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { createWordImageUrlLoader, loadWordImageUrls } from '../src/learning/word-image-manifest.js'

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
