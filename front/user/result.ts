import type { DemarchePrefill } from './api'
import { formatValue } from './format'

export interface Demarche {
  url: string
  prefill: DemarchePrefill | null
}

export function isHttpsUrl(value: unknown): value is string {
  return typeof value === 'string' && URL.canParse(value) && new URL(value).protocol === 'https:'
}

export function presentMainValue(output: Record<string, unknown> | undefined): string | null {
  const value = output?.value
  return value === null || value === undefined
    ? null
    : formatValue(value)
}

export function toDemarche(output: Record<string, unknown> | undefined): Demarche | null {
  const metadata = isRecord(output?.metadata)
    ? output.metadata
    : {}
  if (!isHttpsUrl(metadata.redirect_url)) {
    return null
  }
  return {
    url: metadata.redirect_url,
    prefill: isDemarchePrefill(metadata.demarche_prefill)
      ? metadata.demarche_prefill
      : null,
  }
}

function isDemarchePrefill(value: unknown): value is DemarchePrefill {
  return isRecord(value) && typeof value.demarche_id === 'string' && isRecord(value.prefill_body)
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}
