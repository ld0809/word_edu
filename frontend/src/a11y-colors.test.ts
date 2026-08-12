import { describe, expect, it } from 'vitest'
import styles from './styles.css?raw'

function luminance(hex: string) {
  const channels = [0, 2, 4]
    .map((offset) => Number.parseInt(hex.slice(offset, offset + 2), 16) / 255)
    .map((channel) =>
      channel <= 0.03928
        ? channel / 12.92
        : ((channel + 0.055) / 1.055) ** 2.4,
    )
  return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722
}

function contrast(foreground: string, background: string) {
  const values = [luminance(foreground), luminance(background)].sort(
    (left, right) => right - left,
  )
  return (values[0] + 0.05) / (values[1] + 0.05)
}

describe('small-text color contrast', () => {
  it.each([
    ['68736d', 'ffffff'],
    ['5d6962', 'ffffff'],
    ['5d6962', 'f3f5f4'],
    ['66716b', 'ffffff'],
    ['66716b', 'f7f8f7'],
    ['176b4a', 'ffffff'],
    ['8a5610', 'fff4df'],
  ])('keeps #%s readable on #%s', (foreground, background) => {
    expect(styles.toLowerCase()).toContain(`#${foreground}`)
    expect(contrast(foreground, background)).toBeGreaterThanOrEqual(4.5)
  })
})
