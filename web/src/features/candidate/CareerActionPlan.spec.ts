// @vitest-environment jsdom
import { createApp, h, nextTick } from 'vue'
import { describe, expect, it } from 'vitest'
import CareerActionPlan from '@/features/candidate/CareerActionPlan.vue'
import type { CandidateCareerPath } from '@/features/candidate/types/careerGuidance'

describe('CareerActionPlan', () => {
  it('should show evidence-backed priorities and distinguish practice from employer questions', () => {
    const path: CandidateCareerPath = {
      value: 'data', label: 'Data Engineer', jobs: 4, covered_jobs: 3,
      degraded_jobs: 0,
      oldest_observation: '', latest_observation: '',
      skills: [
        { label: 'Python', jobs: 2, required_jobs: 1, preferred_jobs: 0, selected: true, examples: [] },
        { label: 'SQL', jobs: 2, required_jobs: 1, preferred_jobs: 0, selected: false, examples: [{
          title: 'Data role', source_url: 'https://example.invalid/job', provider_id: 'test',
          observed_at: '', attribution: 'Example',
        }] },
      ],
    }
    const host = document.createElement('div')
    const app = createApp({ render: () => h(CareerActionPlan, { path }, { default: ({ toggleSkill }: { toggleSkill: (label: string) => void }) => ['Python', 'SQL'].map(label => h('button', { onClick: () => toggleSkill(label) }, label)) }) })
    app.mount(host)
    try {
      expect(host.textContent).toContain('small sample')
      expect(host.textContent).toContain('Your selected skills mentioned in these listings include Python')
      expect(host.textContent).toContain("not a qualification assessment or an employer's interview questions")
      expect(host.textContent).toContain('Portfolio project starting point')
      expect(host.textContent).toContain('Interview practice')
    } finally {
      app.unmount()
    }
  })

  it('should build and edit a roadmap from explicitly chosen skills', async () => {
    const skill = (label: string) => ({ label, jobs: 1, required_jobs: 0, preferred_jobs: 0, selected: false, examples: [] })
    const path: CandidateCareerPath = { value: 'data', label: 'Data Engineer', jobs: 1, covered_jobs: 1, degraded_jobs: 0, oldest_observation: '', latest_observation: '', skills: [skill('SQL'), skill('Python')] }
    const host = document.createElement('div')
    const app = createApp({ render: () => h(CareerActionPlan, { path }, { default: ({ toggleSkill }: { toggleSkill: (label: string) => void }) => ['Python', 'SQL'].map(label => h('button', { onClick: () => toggleSkill(label) }, label)) }) })
    document.body.append(host)
    app.mount(host)
    try {
      const inputs = host.querySelectorAll<HTMLButtonElement>(':scope > button')
      inputs[0]!.click()
      await nextTick()
      inputs[1]!.click()
      await nextTick()
      expect(host.textContent).toContain('Learn the fundamentals of SQL')
      expect(host.textContent).toContain('Learn the fundamentals of Python')
      host.querySelector<HTMLButtonElement>('[aria-label="Move SQL earlier"]')!.click()
      await nextTick()
      const roadmap = host.querySelector('[aria-label="Remove SQL from roadmap"]')!.closest('ol')!
      expect(roadmap.firstElementChild?.textContent).toContain('SQL')
      host.querySelector<HTMLButtonElement>('[aria-label="Remove SQL from roadmap"]')!.click()
      await nextTick()
      expect(host.textContent).not.toContain('Learn the fundamentals of SQL')
    } finally {
      app.unmount()
      host.remove()
    }
  })

  it('should render a role roadmap in the supplied results column', async () => {
    const path: CandidateCareerPath = {
      value: 'data', label: 'Data Engineer', jobs: 1, covered_jobs: 1,
      degraded_jobs: 0,
      oldest_observation: '', latest_observation: '',
      skills: [{ label: 'SQL', jobs: 1, required_jobs: 0, preferred_jobs: 0, selected: false, examples: [] }],
    }
    const host = document.createElement('div')
    const results = document.createElement('aside')
    document.body.append(host, results)
    const app = createApp({ render: () => h(CareerActionPlan, { path, roadmapTarget: results }, { default: ({ toggleSkill }: { toggleSkill: (label: string) => void }) => h('button', { onClick: () => toggleSkill('SQL') }, 'Add SQL') }) })
    app.mount(host)
    try {
      expect(host.querySelector('[aria-label="Data Engineer transition roadmap"]')).toBeNull()
      expect(results.textContent).toContain('Data Engineer transition roadmap')
      host.querySelector<HTMLButtonElement>(':scope > button')!.click()
      await nextTick()
      expect(results.textContent).toContain('Learn the fundamentals of SQL')
    } finally {
      app.unmount()
      host.remove()
      results.remove()
    }
  })
})
