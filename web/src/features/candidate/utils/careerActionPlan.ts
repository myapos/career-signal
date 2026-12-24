import type { CandidateCareerPath, CandidateCareerSkill } from '@/features/candidate/types/careerGuidance'

/** Derive reproducible suggestions from a role's current listing evidence. */
export function careerActionPlan(path: CandidateCareerPath) {
  const withEvidence = (skill: CandidateCareerSkill) => skill.jobs > 0
  const strengths = path.skills.filter((skill) => skill.selected && withEvidence(skill))
  const priorities = path.skills
    .filter((skill) => !skill.selected && withEvidence(skill))
    .sort((a, b) => b.required_jobs - a.required_jobs || b.jobs - a.jobs || a.label.localeCompare(b.label))
  return { strengths, priorities }
}
