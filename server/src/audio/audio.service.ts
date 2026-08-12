import { createReadStream, realpathSync } from 'node:fs'
import { extname, isAbsolute, relative, resolve } from 'node:path'
import { Inject, Injectable, StreamableFile } from '@nestjs/common'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'
import { throwApiError } from '../auth/auth.service.js'
import { DatabaseService } from '../database/database.service.js'

const AUDIO_CONTENT_TYPES: Record<string, string> = {
  '.mp3': 'audio/mpeg',
  '.ogg': 'audio/ogg',
  '.wav': 'audio/wav',
}

@Injectable()
export class AudioService {
  constructor(
    @Inject(DatabaseService) private readonly databases: DatabaseService,
    @Inject(APP_OPTIONS) private readonly options: AppOptions,
  ) {}

  openWordAudio(wordId: string): StreamableFile {
    const row = this.databases.vocabulary
      .prepare(
        `SELECT audio_path
         FROM pronunciation_enrichments
         WHERE entry_id = ?
           AND audio_path IS NOT NULL
           AND trim(audio_path) <> ''
           AND status = 'downloaded_pending'
         ORDER BY id
         LIMIT 1`,
      )
      .get(wordId) as { audio_path: string } | undefined
    if (!row) {
      throwApiError(404, 'AUDIO_NOT_FOUND', '该单词暂无可用音频')
    }

    const candidate = resolve(this.options.workspaceRoot, row.audio_path)
    let audioRoot: string
    let realCandidate: string
    try {
      audioRoot = realpathSync(this.options.audioRoot)
      realCandidate = realpathSync(candidate)
    } catch {
      throwApiError(404, 'AUDIO_NOT_FOUND', '音频文件不存在')
    }
    const relativePath = relative(audioRoot, realCandidate)
    if (relativePath.startsWith('..') || isAbsolute(relativePath)) {
      throwApiError(400, 'AUDIO_PATH_INVALID', '音频路径不合法')
    }

    const contentType = AUDIO_CONTENT_TYPES[extname(realCandidate).toLowerCase()]
    if (!contentType) {
      throwApiError(415, 'AUDIO_TYPE_NOT_SUPPORTED', '音频格式不受支持')
    }
    return new StreamableFile(createReadStream(realCandidate), {
      type: contentType,
      disposition: 'inline',
    })
  }
}
