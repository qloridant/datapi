import { describe, expect, it } from 'vitest'
import { presentAlgorithm, presentPivotData, presentQuotientFamilial } from './data'
import apiParticulier from './fixtures/apiparticulier.json' with { type: 'json' }
import catalog from './fixtures/catalog.json' with { type: 'json' }
import pivot from './fixtures/pivot.json' with { type: 'json' }

describe('presentPivotData', () => {
  it('labels the identity that FranceConnect gives, with the date in French', () => {
    expect(presentPivotData(pivot.pivot_data)).toEqual({
      title: 'Identité',
      source: 'franceconnect',
      sourceLabel: 'FranceConnect',
      items: [
        { label: 'Prénoms', value: 'Alice Juliette' },
        { label: 'Nom', value: 'CHAMPION' },
        { label: 'Date de naissance', value: '2 mai 2009' },
        { label: 'Adresse électronique', value: 'tonegellaf-0100@yopmail.com' },
      ],
    })
  })

  it('leaves out an item that FranceConnect does not give', () => {
    expect(presentPivotData({ family_name: 'CHAMPION' }).items).toEqual([
      { label: 'Nom', value: 'CHAMPION' },
    ])
  })
})

describe('presentQuotientFamilial', () => {
  it('labels the quotient familial and names its provider', () => {
    expect(presentQuotientFamilial(apiParticulier.apiparticulier)).toEqual({
      title: 'Quotient familial',
      source: 'apiparticulier',
      sourceLabel: 'API Particulier (CNAF)',
      items: [
        { label: 'Quotient familial', value: '2\u202F550' },
        { label: 'Période', value: '02/2024' },
        { label: 'Allocataires', value: 'GEORGES MARTIN' },
        { label: 'Adresse', value: '1 RUE MONTORGUEIL, 75002 PARIS' },
      ],
    })
  })

  it('gives nothing when API Particulier did not answer', () => {
    expect(presentQuotientFamilial(null)).toBeNull()
  })
})

describe('presentAlgorithm', () => {
  it('says that the data of an algorithm with a mapping is prefilled, before the tags of its manifest', () => {
    expect(presentAlgorithm(catalog.algorithms[0]!).tags).toEqual([
      'Données préremplies',
      'example',
      'python',
      'regalgo',
    ])
  })

  it('says that the user fills the data of an algorithm without mapping', () => {
    expect(presentAlgorithm({ ...catalog.algorithms[0]!, has_fc_mapping: false, tags: [] }).tags).toEqual(['Saisie manuelle'])
  })
})
