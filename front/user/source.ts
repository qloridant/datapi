import type { Source } from './api'

const SOURCE_LABELS: Record<Source, string> = {
  franceconnect: 'FranceConnect',
  apiparticulier: 'API Particulier',
}

export function describeSource(source: Source, provider?: string | null): string {
  return provider
    ? `${SOURCE_LABELS[source]} (${provider})`
    : SOURCE_LABELS[source]
}
