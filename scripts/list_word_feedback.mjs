import Database from 'better-sqlite3'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const dbPath = resolve(projectRoot, process.env.LEARNING_DB_PATH ?? 'db/learning_app.sqlite')
const issueType = process.argv.find((arg) => arg.startsWith('--issueType='))?.slice('--issueType='.length)
const status = process.argv.find((arg) => arg.startsWith('--status='))?.slice('--status='.length) ?? 'open'
const wordId = process.argv.find((arg) => arg.startsWith('--wordId='))?.slice('--wordId='.length)

const database = new Database(dbPath, { readonly: true, fileMustExist: true })
const clauses = ['status = ?']
const params = [status]
if (issueType) {
  clauses.push('issue_type = ?')
  params.push(issueType)
}
if (wordId) {
  clauses.push('word_id = ?')
  params.push(wordId)
}

const rows = database
  .prepare(
    `SELECT word_id, lemma, issue_type, COUNT(*) AS count, MAX(created_at) AS latest_created_at
     FROM word_feedback
     WHERE ${clauses.join(' AND ')}
     GROUP BY word_id, lemma, issue_type
     ORDER BY count DESC, latest_created_at DESC`,
  )
  .all(...params)
database.close()
console.log(JSON.stringify({ status, issueType: issueType ?? null, wordId: wordId ?? null, summary: rows }, null, 2))
