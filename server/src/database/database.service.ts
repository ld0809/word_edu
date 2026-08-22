import { mkdirSync } from 'node:fs'
import { dirname } from 'node:path'
import { Inject, Injectable, type OnModuleDestroy, type OnModuleInit } from '@nestjs/common'
import Database from 'better-sqlite3'
import { APP_OPTIONS, type AppOptions } from '../app-options.js'

@Injectable()
export class DatabaseService implements OnModuleInit, OnModuleDestroy {
  private learningDatabase?: Database.Database
  private vocabularyDatabase?: Database.Database

  constructor(@Inject(APP_OPTIONS) private readonly options: AppOptions) {}

  onModuleInit() {
    mkdirSync(dirname(this.options.learningDbPath), { recursive: true })
    this.learningDatabase = new Database(this.options.learningDbPath)
    this.learningDatabase.pragma('journal_mode = WAL')
    this.learningDatabase.pragma('busy_timeout = 5000')
    this.learningDatabase.pragma('foreign_keys = ON')
    this.migrateLearningDatabase()

    this.vocabularyDatabase = new Database(this.options.vocabularyDbPath, {
      readonly: true,
      fileMustExist: true,
    })
    this.vocabularyDatabase.pragma('busy_timeout = 5000')
    this.vocabularyDatabase.pragma('query_only = ON')
  }

  onModuleDestroy() {
    this.vocabularyDatabase?.close()
    this.learningDatabase?.close()
  }

  get learning(): Database.Database {
    if (!this.learningDatabase) {
      throw new Error('Learning database has not been initialized')
    }
    return this.learningDatabase
  }

  get vocabulary(): Database.Database {
    if (!this.vocabularyDatabase) {
      throw new Error('Vocabulary database has not been initialized')
    }
    return this.vocabularyDatabase
  }

  private migrateLearningDatabase() {
    this.learning.exec(`
      CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        learning_stage TEXT CHECK (learning_stage IS NULL OR learning_stage IN ('elementary', 'middle', 'high')),
        current_textbook_id TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS verification_codes (
        id TEXT PRIMARY KEY,
        email TEXT NOT NULL,
        purpose TEXT NOT NULL CHECK (purpose IN ('register')),
        code_hash TEXT NOT NULL,
        requested_at TEXT NOT NULL,
        expires_at TEXT NOT NULL,
        consumed_at TEXT,
        attempt_count INTEGER NOT NULL DEFAULT 0,
        max_attempts INTEGER NOT NULL,
        CHECK (attempt_count >= 0),
        CHECK (max_attempts > 0)
      );

      CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        token_hash TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL,
        expires_at TEXT NOT NULL,
        last_seen_at TEXT NOT NULL,
        invalidated_at TEXT
      );

      CREATE TABLE IF NOT EXISTS learning_sessions (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        unit_id TEXT,
        textbook_id TEXT,
        status TEXT NOT NULL CHECK (status IN ('active', 'completed')),
        current_index INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        completed_at TEXT
      );

      CREATE TABLE IF NOT EXISTS learning_session_items (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL REFERENCES learning_sessions(id) ON DELETE CASCADE,
        position INTEGER NOT NULL,
        word_id TEXT NOT NULL,
        item_type TEXT NOT NULL CHECK (item_type IN ('review', 'new')),
        UNIQUE (session_id, position),
        UNIQUE (session_id, word_id)
      );

      CREATE TABLE IF NOT EXISTS learning_records (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL REFERENCES learning_sessions(id) ON DELETE CASCADE,
        word_id TEXT NOT NULL,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        learned_at TEXT NOT NULL,
        score REAL,
        process_data TEXT,
        UNIQUE (session_id, word_id)
      );

      CREATE TABLE IF NOT EXISTS auth_throttle_events (
        id TEXT PRIMARY KEY,
        request_id TEXT NOT NULL,
        action TEXT NOT NULL,
        subject TEXT NOT NULL,
        occurred_at TEXT NOT NULL,
        expires_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS word_feedback (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        word_id TEXT NOT NULL,
        lemma TEXT NOT NULL,
        session_id TEXT REFERENCES learning_sessions(id) ON DELETE SET NULL,
        issue_type TEXT NOT NULL CHECK (
          issue_type IN (
            'image_mismatch',
            'definition_incomplete',
            'forms_incomplete',
            'example_error'
          )
        ),
        status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved')),
        note TEXT,
        created_at TEXT NOT NULL,
        resolved_at TEXT
      );

      CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        event_type TEXT NOT NULL,
        event_data TEXT,
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_verification_codes_email_requested
        ON verification_codes(email, requested_at DESC);
      CREATE INDEX IF NOT EXISTS idx_sessions_token_hash ON sessions(token_hash);
      CREATE INDEX IF NOT EXISTS idx_learning_sessions_user_status
        ON learning_sessions(user_id, status, created_at DESC);
      CREATE UNIQUE INDEX IF NOT EXISTS idx_learning_sessions_one_active_per_user
        ON learning_sessions(user_id) WHERE status = 'active';
      CREATE INDEX IF NOT EXISTS idx_learning_records_user_word_time
        ON learning_records(user_id, word_id, learned_at DESC);
      CREATE INDEX IF NOT EXISTS idx_auth_throttle_action_subject_expiry
        ON auth_throttle_events(action, subject, expires_at);
      CREATE INDEX IF NOT EXISTS idx_auth_throttle_request
        ON auth_throttle_events(request_id);
      CREATE INDEX IF NOT EXISTS idx_word_feedback_issue_status_time
        ON word_feedback(issue_type, status, created_at DESC);
      CREATE INDEX IF NOT EXISTS idx_word_feedback_word_status
        ON word_feedback(word_id, status, created_at DESC);
      CREATE INDEX IF NOT EXISTS idx_events_type_created
        ON events(event_type, created_at DESC);
      CREATE INDEX IF NOT EXISTS idx_events_user_created
        ON events(user_id, created_at DESC);
    `)
    this.addColumnIfMissing('users', 'current_textbook_id', 'TEXT')
    this.addColumnIfMissing('learning_sessions', 'textbook_id', 'TEXT')
  }

  /** SQLite CREATE TABLE IF NOT EXISTS cannot evolve existing tables; add columns for upgrades. */
  private addColumnIfMissing(table: string, column: string, definition: string) {
    const columns = this.learning.prepare(`PRAGMA table_info(${table})`).all() as Array<{
      name: string
    }>
    if (!columns.some((row) => row.name === column)) {
      this.learning.exec(`ALTER TABLE ${table} ADD COLUMN ${column} ${definition}`)
    }
  }
}
