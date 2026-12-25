import type { CandidateMatch } from '@/features/candidate/types/candidateMatch'

export function explainCandidateMatch(match: CandidateMatch): string[] {
  const reasons: string[] = []
  if (match.target_role_match === true) {
    reasons.push('This listing is in your selected target role group.')
  } else if (match.target_role_match === false) {
    reasons.push(
      'This listing is outside your selected target role group but matches selected skills.',
    )
  }

  reasons.push(
    `Profile-selected skills mentioned: ${match.matched_skills.join(', ')}.`,
  )
  if (match.unselected_skills.length) {
    reasons.push(
      `Other tracked skills mentioned: ${match.unselected_skills.join(', ')}.`,
    )
  }

  const required = Object.keys(
    match.description_skill_priorities?.required ?? {},
  ).sort()
  const preferred = Object.keys(
    match.description_skill_priorities?.preferred ?? {},
  ).sort()
  if (required.length) {
    reasons.push(
      `The listing labels these skills as required: ${required.join(', ')}.`,
    )
  }
  if (preferred.length) {
    reasons.push(`The listing labels these skills as preferred: ${preferred.join(', ')}.`)
  }

  if (match.work_policy_fit === 'preferred') {
    reasons.push('The listed work setup matches your preference.')
  } else if (match.work_policy_fit === 'different') {
    reasons.push(
      `The listed work setup is ${match.work_policy}, not your preference.`,
    )
  } else if (match.work_policy_fit === 'unspecified') {
    reasons.push('The listing does not specify its work setup.')
  }

  if (match.seniority_fit === 'preferred') {
    const source = match.seniority_source === 'title'
      ? 'job title'
      : match.seniority_source === 'provider'
        ? 'provider'
        : 'listing'
    reasons.push(
      `The target seniority matches the ${match.seniority} level reported by the ${source}.`,
    )
  } else if (match.seniority_fit === 'different') {
    reasons.push(`The reported seniority (${match.seniority}) differs from your target.`)
  } else if (match.seniority_fit === 'unspecified') {
    reasons.push('Seniority is unclear in the listing.')
  }

  if (match.experience_fit === 'meets_floor') {
    reasons.push('The recognized seniority meets the selected experience floor.')
  } else if (match.experience_fit === 'below_floor') {
    reasons.push('The recognized seniority is below the selected experience floor.')
  } else if (match.experience_fit === 'unspecified') {
    reasons.push('Experience relevance is unclear from the listing.')
  }

  if (match.employment_type_fit === 'preferred') {
    reasons.push('The employment type matches your preference.')
  } else if (match.employment_type_fit === 'different') {
    reasons.push(
      `The listed employment type (${match.employment_type ?? 'unknown'}) differs from your preference.`,
    )
  } else if (match.employment_type_fit === 'unspecified') {
    reasons.push('The listing does not specify its employment type.')
  }

  if (match.eligibility_text) {
    reasons.push(`Provider-listed eligible locations: ${match.eligibility_text}.`)
  }

  return reasons
}
