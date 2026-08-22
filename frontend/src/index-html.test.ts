import { describe, expect, it } from 'vitest'
import indexHtml from '../index.html?raw'

describe('static app metadata', () => {
  it('uses the current product identity before React loads', () => {
    expect(indexHtml).toContain(
      '<title>知词 · 高中英语单词学习，人教版 7 册全覆盖</title>',
    )
    expect(indexHtml).toContain(
      'content="知词 · 高中英语单词学习。人教版必修与选择性必修 7 册教材词汇全覆盖，间隔重复算法自动安排复习与新词，构词拆解与中文助记帮助理解式记忆。免费注册使用。"',
    )
    expect(indexHtml).not.toContain('challenge')
  })
})
