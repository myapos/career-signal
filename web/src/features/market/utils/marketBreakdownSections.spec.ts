import { describe, expect, it } from 'vitest'
import type { MarketBucket } from '@/api/types/responses'
import { bucketLabel, buildBreakdownSections, rankedBarMaximum } from '@/features/market/utils/marketBreakdownSections'

describe('market breakdown sections', () => {
  const date = new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeZone: 'UTC' })
  const remote: MarketBucket = {
    dimension: 'work_policy', value: 'remote', label: null, jobs: 5,
    oldest_observation: '2026-01-01T10:00:00Z', latest_observation: '2026-01-01T14:00:00Z',
  }
  const onsite = { ...remote, value: 'onsite', jobs: 3 }

  it('should prefer a display label and humanize a category without one', () => {
    const bucket = { ...remote, value: 'full_time' }
    expect(bucketLabel(bucket)).toBe('full time')
    expect(bucketLabel({ ...bucket, label: 'Full-time' })).toBe('Full-time')
  })

  it('should round the ranked chart axis up to a multiple of five', () => {
    expect(rankedBarMaximum([])).toBe(5)
    expect(rankedBarMaximum([{ bucket: remote }, { bucket: { ...onsite, jobs: 12 } }])).toBe(15)
  })

  it('should include only selected table dimensions in display order', () => {
    const seniority = { ...remote, dimension: 'seniority' as const, value: 'senior' }
    const sections = buildBreakdownSections([seniority, onsite, remote], ['salary', 'role', 'work_policy'], date)
    expect(sections.map(({ field }) => field)).toEqual(['work_policy', 'role'])
    expect(sections[0].rows.map(({ bucket }) => bucket.value)).toEqual(['onsite', 'remote'])
    expect(sections[1].rows).toEqual([])
    expect(sections[1].sharedWindow).toBeUndefined()
  })

  it('should sort role groups by display label while preserving other breakdowns’ order', () => {
    const frontend: MarketBucket = {
      ...remote, dimension: 'role', value: 'family:frontend-engineer', label: 'Frontend Engineer',
    }
    const account: MarketBucket = {
      ...frontend, value: 'title:account executive', label: 'Account Executive', jobs: 2,
    }
    const [policy, roles] = buildBreakdownSections(
      [remote, onsite, frontend, account], ['work_policy', 'role'], date,
    )
    expect(policy.rows.map(({ bucket }) => bucket)).toEqual([remote, onsite])
    expect(roles.rows.map(({ bucket }) => bucket)).toEqual([account, frontend])
  })

  it('should show one shared date when every row has the same displayed window', () => {
    const [section] = buildBreakdownSections([remote, onsite], ['work_policy'], date)
    expect(section.sharedWindow).toBe('Jan 1, 2026')
  })

  it('should keep separate row windows when dates differ', () => {
    const mixed = { ...onsite, latest_observation: '2026-01-03T14:00:00Z' }
    const [section] = buildBreakdownSections([remote, mixed], ['work_policy'], date)
    expect(section.sharedWindow).toBeUndefined()
    expect(section.rows.map(({ observed }) => observed))
      .toEqual(['Jan 1, 2026', 'Jan 1, 2026 – Jan 3, 2026'])
  })
})
