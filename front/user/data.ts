import type { Algorithm, Source } from './api'
import { formatDate, formatValue } from './format'
import { describeSource } from './source'

export interface DataItem {
  label: string
  value: string
}

export interface DataGroup {
  title: string
  source: Source
  sourceLabel: string
  items: DataItem[]
}

export interface AlgorithmSummary {
  id: string
  title: string
  description: string
  tags: string[]
}

export function presentAlgorithm(algorithm: Algorithm): AlgorithmSummary {
  return {
    id: algorithm.id,
    title: algorithm.title,
    description: algorithm.description,
    tags: [
      algorithm.has_fc_mapping
        ? 'Données préremplies'
        : 'Saisie manuelle',
      ...algorithm.tags,
    ],
  }
}

const PIVOT_LABELS: Record<string, string> = {
  given_name: 'Prénoms',
  family_name: 'Nom',
  birthdate: 'Date de naissance',
  email: 'Adresse électronique',
}

export function presentPivotData(pivot: Record<string, unknown>): DataGroup {
  return {
    title: 'Identité',
    source: 'franceconnect',
    sourceLabel: describeSource('franceconnect'),
    items: Object.entries(PIVOT_LABELS)
      .filter(([name]) => typeof pivot[name] === 'string' && pivot[name] !== '')
      .map(([name, label]) => ({
        label,
        value: name === 'birthdate'
          ? formatDate(pivot[name] as string)
          : pivot[name] as string,
      })),
  }
}

// the answer of API Particulier to /v3/dss/quotient_familial, kept by the session of the user
export function presentQuotientFamilial(answer: unknown): DataGroup | null {
  const data = asRecord(asRecord(answer)?.data)
  const quotient = asRecord(data?.quotient_familial)
  if (!data || !quotient) {
    return null
  }
  const address = asRecord(data.adresse)
  const recipients = asRecords(data.allocataires).map(person => [person.prenoms, person.nom_usage ?? person.nom_naissance].filter(isText).join(' '))
  const items: DataItem[] = [
    {
      label: 'Quotient familial',
      value: isNumber(quotient.valeur)
        ? formatValue(quotient.valeur)
        : '',
    },
    {
      label: 'Période',
      value: [quotient.mois, quotient.annee].filter(isNumber).map(part => String(part).padStart(2, '0')).join('/'),
    },
    {
      label: 'Allocataires',
      value: recipients.join(', '),
    },
    {
      label: 'Adresse',
      value: [address?.numero_libelle_voie, address?.code_postal_ville].filter(isText).join(', '),
    },
  ]
  return {
    title: 'Quotient familial',
    source: 'apiparticulier',
    sourceLabel: describeSource('apiparticulier', isText(quotient.fournisseur)
      ? quotient.fournisseur
      : null),
    items: items.filter(item => item.value !== ''),
  }
}

function isText(value: unknown): value is string {
  return typeof value === 'string' && value !== ''
}

function isNumber(value: unknown): value is number {
  return typeof value === 'number'
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
    ? value as Record<string, unknown>
    : null
}

function asRecords(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.map(asRecord).filter(item => item !== null)
    : []
}
