import { describe, expect, it } from 'vitest'
import type { MarketBucket } from '@/api/types/responses'
import {
  breakdownJobsUrl, readBreakdownSelection, withBreakdownSelection,
} from '@/features/market/utils/marketBreakdownQuery'

describe('market breakdown query', () => {
  it('should default to work policy when no supported selection is present', () => {
    expect(readBreakdownSelection('')).toEqual(['work_policy'])
    expect(readBreakdownSelection('?breakdown=obsolete')).toEqual(['work_policy'])
  })

  it('should support multiple unique selections and preserve unrelated URL state', () => {
    const selection = readBreakdownSelection('?breakdown=salary&breakdown=role&breakdown=salary')
    expect(selection).toEqual(['role', 'salary'])

    const url = withBreakdownSelection('https://example.test/market?breakdown=skill&source=demo#market', selection)
    expect(url.searchParams.getAll('breakdown')).toEqual(['role', 'salary'])
    expect(url.searchParams.get('source')).toBe('demo')
    expect(url.hash).toBe('#market')
    expect(readBreakdownSelection(url.search)).toEqual(selection)
  })

  it('should round-trip a choice to hide every breakdown', () => {
    const url = withBreakdownSelection('https://example.test/market?breakdown=salary', [])
    expect(url.searchParams.getAll('breakdown')).toEqual([''])
    expect(readBreakdownSelection(url.search)).toEqual([])
  })

  it('should encode exact labels and fall back to the bucket value', () => {
    const bucket = {
      dimension: 'company', label: 'Fictional & Co', value: 'fictional & co',
      jobs: 1, oldest_observation: '2026-01-01', latest_observation: '2026-01-01',
    } satisfies MarketBucket
    expect(breakdownJobsUrl(bucket)).toBe('/?company=Fictional+%26+Co')
    expect(breakdownJobsUrl({ ...bucket, dimension: 'work_policy', label: null, value: 'remote' }))
      .toBe('/?work_policy=remote')
  })
})
