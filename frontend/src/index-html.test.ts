import { describe, expect, it } from 'vitest'
import indexHtml from '../index.html?raw'

describe('static app metadata', () => {
  it('uses the current product identity before React loads', () => {
    expect(indexHtml).toContain('<title>知词 · 高中英语学习</title>')
    expect(indexHtml).toContain(
      'content="知词高中英语学习，按学习记录安排复习与新词。"',
    )
    expect(indexHtml).not.toContain('challenge')
  })
})
