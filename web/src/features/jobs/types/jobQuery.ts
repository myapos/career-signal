import type { jobFilterLabels } from '@/features/jobs/utils/jobQuery'

export type JobQuery = Record<keyof typeof jobFilterLabels, string>
