import { routes } from '../routes'

export type Source = 'franceconnect' | 'apiparticulier'

export interface JsonSchemaObject {
  [keyword: string]: unknown
  title?: string
  description?: string
  properties?: Record<string, JsonSchemaObject>
}

export interface Algorithm {
  id: string
  title: string
  description: string
  org: string
  version: string
  tags: string[]
  has_fc_mapping: boolean
}

export interface FieldMetadata {
  path: string
  value: unknown
  has_fc_value: boolean
  source: Source | null
  provider?: string | null
  label: string
}

export interface Manifest {
  'id': string
  'dct:title'?: string
  'description'?: string
  'input_schema': JsonSchemaObject
  'output_schema'?: JsonSchemaObject
}

export interface AlgorithmDetail {
  manifest: Manifest
  field_metadata: FieldMetadata[]
}

export interface DemarchePrefill {
  demarche_id: string
  prefill_body: Record<string, unknown>
}

export interface Execution {
  status: string
  output?: Record<string, unknown>
  error?: string
}

export class SessionRequired extends Error {}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (response.status === 401) {
    window.location.assign(routes.userLogin)
    throw new SessionRequired()
  }
  const body = await response.json().catch(() => ({})) as { detail?: unknown }
  if (!response.ok) {
    throw new ApiError(response.status, typeof body.detail === 'string'
      ? body.detail
      : String(response.status))
  }
  return body as T
}

function post<T>(path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export async function fetchPivotData(): Promise<Record<string, unknown>> {
  return (await request<{ pivot_data: Record<string, unknown> }>('/user/pivot')).pivot_data
}

export async function fetchApiParticulier(): Promise<unknown> {
  return (await request<{ apiparticulier: unknown }>('/user/apiparticulier')).apiparticulier
}

export async function fetchAlgorithms(): Promise<Algorithm[]> {
  return (await request<{ algorithms: Algorithm[] }>('/user/catalog')).algorithms
}

export function fetchAlgorithm(manifest: string): Promise<AlgorithmDetail> {
  return request<AlgorithmDetail>(`/user/catalog/${encodeURIComponent(manifest)}`)
}

export function executeAlgorithm(manifest: string, input: unknown): Promise<Execution> {
  return post<Execution>(`/user/execute/${encodeURIComponent(manifest)}`, { input })
}

export async function createPrefilledDossier(prefill: DemarchePrefill): Promise<unknown> {
  return (await post<{ dossier_url?: unknown }>('/user/demarche-prefill', prefill)).dossier_url
}
