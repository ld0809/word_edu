import { Controller, Get, Inject, Param, Query } from '@nestjs/common'
import { throwApiError } from '../auth/auth.service.js'
import { PublicService } from './public.service.js'

/** Unauthenticated catalog endpoints backing the SEO landing, index, and detail pages. */
@Controller('public')
export class PublicController {
  constructor(@Inject(PublicService) private readonly publicService: PublicService) {}

  /** Landing-page stats: total words, textbook list with word counts. */
  @Get('landing')
  landing() {
    return this.publicService.landing()
  }

  /** Word index for /words: filter by textbook / initial letter / prefix, paginated. */
  @Get('words')
  listWords(
    @Query('textbookId') textbookId?: string,
    @Query('letter') letter?: string,
    @Query('q') q?: string,
    @Query('page') page?: string,
    @Query('pageSize') pageSize?: string,
  ) {
    return this.publicService.listWords({
      textbookId: textbookId?.trim() || undefined,
      letter: letter?.trim() || undefined,
      q: q?.trim() || undefined,
      page: parsePositiveInt(page),
      pageSize: parsePositiveInt(pageSize),
    })
  }

  /** Word detail for /words/:id (also used to prerender static SEO pages). */
  @Get('words/:id')
  getWord(@Param('id') id: string) {
    const word = this.publicService.getWord(id)
    if (!word) {
      throwApiError(404, 'WORD_NOT_FOUND', '词条不存在')
    }
    return { word }
  }
}

function parsePositiveInt(value: string | undefined): number | undefined {
  if (!value) return undefined
  const parsed = Number.parseInt(value, 10)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}
