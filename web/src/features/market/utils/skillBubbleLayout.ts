import { hierarchy, pack } from 'd3-hierarchy'
import type { MarketBucket } from '@/api/types/responses'

export const skillBubbleSize = 360

export function skillBubbleLayout(buckets: readonly MarketBucket[]) {
  const root = hierarchy<MarketBucket | null>(null, (bucket) => bucket === null
    ? buckets.filter((item) => item.dimension === 'skill' && item.jobs > 0)
    : undefined)
    .sum((bucket) => bucket?.jobs ?? 0)
    .sort((left, right) => (right.value ?? 0) - (left.value ?? 0))

  return pack<MarketBucket | null>()
    .size([skillBubbleSize, skillBubbleSize])
    .padding(8)(root)
    .leaves()
    .flatMap(({ data, x, y, r }) => data ? [{ bucket: data, x, y, r }] : [])
}
