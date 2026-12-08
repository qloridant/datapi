import { describe, expect, it } from 'vitest'
import execution from './fixtures/execute.json' with { type: 'json' }
import { presentMainValue, toDemarche } from './result'

describe('presentMainValue', () => {
  it('gives the value of the algorithm as it is', () => {
    expect(presentMainValue(execution.output)).toBe('free')
  })

  it('writes a boolean in French', () => {
    expect(presentMainValue({ value: true })).toBe('Oui')
    expect(presentMainValue({ value: false })).toBe('Non')
  })

  it('writes a number as the recovered data writes it', () => {
    expect(presentMainValue({ value: 2550 })).toBe('2\u202F550')
  })

  it('gives nothing for an output without value', () => {
    expect(presentMainValue({ value: null })).toBeNull()
    expect(presentMainValue(undefined)).toBeNull()
  })
})

describe('toDemarche', () => {
  it('reads the address of the demarche and its prefill', () => {
    expect(toDemarche(execution.output)).toEqual({
      url: execution.output.metadata.redirect_url,
      prefill: execution.output.metadata.demarche_prefill,
    })
  })

  it('keeps a demarche without prefill', () => {
    expect(toDemarche({
      metadata: { redirect_url: 'https://demarche.example/commencer' },
    })).toEqual({
      url: 'https://demarche.example/commencer',
      prefill: null,
    })
  })

  it('gives no demarche for an output without address', () => {
    expect(toDemarche({ value: 'not_eligible', metadata: {} })).toBeNull()
  })

  it('refuses an address that is not in https', () => {
    expect(toDemarche({
      metadata: { redirect_url: 'javascript:alert(1)' },
    })).toBeNull()
    expect(toDemarche({
      metadata: { redirect_url: 'http://demarche.example' },
    })).toBeNull()
  })
})
