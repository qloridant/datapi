import type { Demarche } from './result'
import { describe, expect, it } from 'vitest'
import { openDemarche } from './demarche'

const prefilled: Demarche = {
  url: 'https://demarche.example/commencer',
  prefill: {
    demarche_id: '1',
    prefill_body: { champ_a: 'b' },
  },
}

function tabOpener() {
  const tab = {
    opener: {} as unknown,
    location: { href: '' },
  }
  return {
    tab,
    openTab: () => tab,
  }
}

describe('openDemarche', () => {
  it('opens the tab before it asks for the prefilled dossier', async () => {
    const calls: string[] = []
    const tab = {
      opener: {} as unknown,
      location: { href: '' },
    }
    await openDemarche(
      prefilled,
      () => {
        calls.push('tab')
        return tab
      },
      async () => {
        calls.push('dossier')
        return 'https://demarche.example/dossiers/1'
      },
    )
    expect(calls).toEqual(['tab', 'dossier'])
    expect(tab.location.href).toBe('https://demarche.example/dossiers/1')
    expect(tab.opener).toBeNull()
  })

  it('opens the demarche without prefill when the dossier is refused', async () => {
    const { tab, openTab } = tabOpener()
    await openDemarche(prefilled, openTab, async () => {
      throw new Error('502')
    })
    expect(tab.location.href).toBe(prefilled.url)
  })

  it('opens the demarche without prefill when the address of the dossier is not in https', async () => {
    const { tab, openTab } = tabOpener()
    await openDemarche(prefilled, openTab, async () => 'http://demarche.example/dossiers/1')
    expect(tab.location.href).toBe(prefilled.url)
  })

  it('asks for no dossier when the demarche has no prefill', async () => {
    const { tab, openTab } = tabOpener()
    let asked = false
    await openDemarche({ url: prefilled.url, prefill: null }, openTab, async () => {
      asked = true
      return undefined
    })
    expect(asked).toBe(false)
    expect(tab.location.href).toBe(prefilled.url)
  })
})
