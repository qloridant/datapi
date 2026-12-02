import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import process from 'node:process'

const RECORDS_DIR = new URL('../.records/', import.meta.url)

await main()

async function main() {
  const url = process.env.REGISTRY_URL
  if (!url) {
    throw new Error('REGISTRY_URL is not set: run this script through the front:records task')
  }
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`${url} answered ${response.status}`)
  }
  const { records } = await response.json()
  rmSync(RECORDS_DIR, { recursive: true, force: true })
  mkdirSync(RECORDS_DIR, { recursive: true })
  for (const record of records) {
    writeFileSync(new URL(`${record['dct:identifier']}.json`, RECORDS_DIR), `${JSON.stringify(record, null, 2)}\n`)
  }
  console.log(`${records.length} records from ${url}`)
}
