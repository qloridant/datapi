import type { AlgorithmDetail } from './api'
import { describe, expect, it } from 'vitest'
import { toUserForm } from './fields'
import executeInput from './fixtures/execute-input.json' with { type: 'json' }
import detail from './fixtures/manifest.json' with { type: 'json' }

const { manifest, field_metadata: fields } = detail as unknown as AlgorithmDetail

describe('toUserForm', () => {
  const form = toUserForm(manifest.input_schema, fields)

  it('answers each field that has a value, at its path, and nothing else', () => {
    expect(form.answers).toEqual(executeInput)
  })

  it('leaves out of the answers a field without value', () => {
    const empty = toUserForm(
      {
        properties: {
          age: {
            type: ['integer', 'null'],
          },
        },
      },
      [
        {
          path: 'age',
          value: null,
          has_fc_value: false,
          source: null,
          label: 'Âge',
        },
      ],
    )
    expect(empty.answers).toEqual({})
  })

  it('lists the recovered data with its value in French and its source', () => {
    expect(form.recovered).toEqual([
      {
        label: 'Date de naissance',
        value: '2 mai 2009',
        source: 'franceconnect',
        sourceLabel: 'FranceConnect',
      },
      {
        label: 'Code postal et commune',
        value: '75002 PARIS',
        source: 'apiparticulier',
        sourceLabel: 'API Particulier (CNAF)',
      },
      {
        label: 'Quotient familial',
        value: '2 550',
        source: 'apiparticulier',
        sourceLabel: 'API Particulier (CNAF)',
      },
    ])
  })

  it('keeps in the form the fields without recovered data, grouped and marked with their default value', () => {
    expect(form.uischema).toEqual({
      type: 'VerticalLayout',
      elements: [
        {
          type: 'Group',
          label: 'Contexte de la règle',
          elements: [
            {
              type: 'Control',
              scope: '#/properties/context/properties/date_evaluation',
              options: { badge: 'Valeur par défaut' },
            },
            {
              type: 'Control',
              scope: '#/properties/context/properties/date_decret_v3',
              options: { badge: 'Valeur par défaut' },
            },
          ],
        },
      ],
    })
  })

  it('marks a field without value as to fill, and titles the group of the data of the user', () => {
    const manual = toUserForm(
      {
        properties: {
          data: {
            properties: {
              age: { type: 'integer' },
            },
          },
        },
      },
      [
        {
          path: 'data.age',
          value: null,
          has_fc_value: false,
          source: null,
          label: 'Âge',
        },
      ],
    )
    expect(manual.recovered).toEqual([])
    expect(manual.uischema).toEqual({
      type: 'VerticalLayout',
      elements: [
        {
          type: 'Group',
          label: 'Vos données',
          elements: [
            {
              type: 'Control',
              scope: '#/properties/data/properties/age',
              options: { badge: 'À compléter' },
            },
          ],
        },
      ],
    })
  })
})
