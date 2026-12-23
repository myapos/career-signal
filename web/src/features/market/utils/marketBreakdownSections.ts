import { listingText } from '@/shared/utils/display'
import type { MarketBucket } from '@/api/types/responses'
import { dimensions } from '@/features/market/utils/marketBreakdownQuery'
import type { BreakdownField } from '@/features/market/types/marketBreakdownQuery'

const displayDate = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })

export function buildBreakdownSections(
  buckets: readonly MarketBucket[],
  selected: readonly BreakdownField[],
  date: Intl.DateTimeFormat = displayDate,
) {
  return dimensions.filter(({ field }) => selected.includes(field)).map((dimension) => {
    const rows = buckets.filter((bucket) => bucket.dimension === dimension.field).map((bucket) => {
      const first = date.format(new Date(bucket.oldest_observation))
      const last = date.format(new Date(bucket.latest_observation))
      return { bucket, observed: first === last ? first : `${first} – ${last}` }
    })
    if (dimension.field === 'role') {
      rows.sort((a, b) => bucketLabel(a.bucket).localeCompare(bucketLabel(b.bucket)))
    }
    const observed = rows[0]?.observed
    return {
      ...dimension,
      rows,
      sharedWindow: observed && rows.every((row) => row.observed === observed) ? observed : undefined,
    }
  })
}

export function bucketLabel(bucket: MarketBucket) {
  return bucket.label ? listingText(bucket.label) : bucket.value.replaceAll('_', ' ')
}

export function rankedBarMaximum(rows: readonly { bucket: MarketBucket }[]) {
  const maximum = Math.max(0, ...rows.map(({ bucket }) => bucket.jobs))
  return Math.max(5, Math.ceil(maximum / 5) * 5)
}
