import { Controller, Get, Inject, Param, UseGuards } from '@nestjs/common'
import { AuthGuard } from '../auth/auth.guard.js'
import { AudioService } from './audio.service.js'

@Controller('audio')
@UseGuards(AuthGuard)
export class AudioController {
  constructor(@Inject(AudioService) private readonly audioService: AudioService) {}

  @Get(':wordId')
  getAudio(@Param('wordId') wordId: string) {
    return this.audioService.openWordAudio(wordId)
  }
}
