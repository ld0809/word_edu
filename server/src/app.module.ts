import 'reflect-metadata'
import { DynamicModule, Module } from '@nestjs/common'
import { APP_OPTIONS, type AppOptionsInput, resolveAppOptions } from './app-options.js'
import { AnalyticsController } from './analytics/analytics.controller.js'
import { AnalyticsService } from './analytics/analytics.service.js'
import { AudioController } from './audio/audio.controller.js'
import { AudioService } from './audio/audio.service.js'
import { AuthController } from './auth/auth.controller.js'
import { AuthGuard } from './auth/auth.guard.js'
import { AuthService } from './auth/auth.service.js'
import { DatabaseService } from './database/database.service.js'
import { LearningController } from './learning/learning.controller.js'
import { LearningService } from './learning/learning.service.js'
import { PublicController } from './public/public.controller.js'
import { PublicService } from './public/public.service.js'
import { UsersController } from './users/users.controller.js'

@Module({})
export class AppModule {
  static register(options: AppOptionsInput = {}): DynamicModule {
    return {
      module: AppModule,
      controllers: [
        AuthController,
        UsersController,
        LearningController,
        AudioController,
        AnalyticsController,
        PublicController,
      ],
      providers: [
        { provide: APP_OPTIONS, useValue: resolveAppOptions(options) },
        DatabaseService,
        AuthService,
        AuthGuard,
        LearningService,
        AudioService,
        AnalyticsService,
        PublicService,
      ],
    }
  }
}
