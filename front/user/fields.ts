import type { UISchemaElement } from '@jsonforms/core'
import type { FieldMetadata, JsonSchemaObject, Source } from './api'
import { formatValue } from './format'
import { describeSource } from './source'

export interface RecoveredField {
  label: string
  value: string
  source: Source
  sourceLabel: string
}

export interface UserForm {
  schema: JsonSchemaObject
  // the fields that the user fills: a field with recovered data is displayed out of the form
  uischema: UISchemaElement
  answers: Record<string, unknown>
  recovered: RecoveredField[]
}

// an algorithm written with regalgo takes the data of the user and the parameters of the rule in these two groups
const GROUP_TITLES: Record<string, string> = {
  data: 'Vos données',
  context: 'Contexte de la règle',
}

export function toUserForm(inputSchema: JsonSchemaObject, fields: FieldMetadata[]): UserForm {
  const answers = emptyGroups(inputSchema)
  for (const field of fields) {
    if (hasValue(field)) {
      setAt(answers, field.path.split('.'), field.value)
    }
  }
  return {
    schema: inputSchema,
    uischema: {
      type: 'VerticalLayout',
      elements: toElements(inputSchema, '#', [], fields),
    } as UISchemaElement,
    answers,
    recovered: fields.filter(isRecovered).map(field => ({
      label: field.label,
      value: formatValue(field.value),
      source: field.source,
      sourceLabel: describeSource(field.source, field.provider),
    })),
  }
}

function toElements(schema: JsonSchemaObject, pointer: string, path: string[], fields: FieldMetadata[]): UISchemaElement[] {
  return Object.entries(schema.properties ?? {}).flatMap(([name, property]) => {
    const scope = `${pointer}/properties/${name}`
    const propertyPath = [...path, name]
    if (property.properties) {
      const elements = toElements(property, scope, propertyPath, fields)
      return elements.length > 0
        ? [
            { type: 'Group', label: property.title ?? GROUP_TITLES[name] ?? name, elements } as UISchemaElement,
          ]
        : []
    }
    const field = fields.find(candidate => candidate.path === propertyPath.join('.'))
    if (field && isRecovered(field)) {
      return []
    }
    return [
      {
        type: 'Control',
        scope,
        options: {
          badge: field && hasValue(field)
            ? 'Valeur par défaut'
            : 'À compléter',
        },
      } as UISchemaElement,
    ]
  })
}

// an empty object for each group: the validation then names each missing field, where it would name the group alone
function emptyGroups(schema: JsonSchemaObject): Record<string, unknown> {
  return Object.fromEntries(
    Object.entries(schema.properties ?? {})
      .filter(([, property]) => property.properties)
      .map(([name, property]) => [
        name,
        emptyGroups(property),
      ]),
  )
}

function isRecovered(field: FieldMetadata): field is FieldMetadata & { source: Source } {
  return field.has_fc_value && field.source !== null
}

function hasValue(field: FieldMetadata): boolean {
  return field.value !== null && field.value !== undefined
}

function setAt(target: Record<string, unknown>, path: string[], value: unknown): void {
  const parents = path.slice(0, -1)
  const parent = parents.reduce<Record<string, unknown>>((current, name) => {
    current[name] ??= {}
    return current[name] as Record<string, unknown>
  }, target)
  parent[path.at(-1)!] = value
}
