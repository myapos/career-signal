import { hierarchy, treemap } from 'd3-hierarchy'
import type { SkillCount } from '@/api/types/responses'

const categories: Record<string, string> = {
  AWS: 'Infrastructure', Azure: 'Infrastructure', GCP: 'Infrastructure',
  Docker: 'Infrastructure', Kubernetes: 'Infrastructure',
  Ansible: 'Infrastructure', Terraform: 'Infrastructure',
  Jenkins: 'Infrastructure', 'GitHub Actions': 'Infrastructure',
  Grafana: 'Infrastructure', Prometheus: 'Infrastructure',
  Angular: 'Frontend', React: 'Frontend', Vue: 'Frontend', 'Next.js': 'Frontend', CSS: 'Frontend',
  'CSS Modules': 'Frontend', HTML: 'Frontend', Sass: 'Frontend',
  'Core Web Vitals': 'Frontend', 'Server-side rendering': 'Frontend',
  'Static site generation': 'Frontend', Storybook: 'Frontend',
  Cypress: 'Testing', Jest: 'Testing', Playwright: 'Testing',
  'React Testing Library': 'Testing', Vitest: 'Testing',
  '.NET': 'Runtimes', 'Node.js': 'Runtimes',
  FastAPI: 'Backend', Flask: 'Backend', Pydantic: 'Backend', SQLAlchemy: 'Backend',
  Django: 'Backend', 'Spring Boot': 'Backend', 'ASP.NET': 'Backend',
  Haystack: 'AI frameworks', LangChain: 'AI frameworks', LangGraph: 'AI frameworks',
  ONNX: 'AI frameworks', PyTorch: 'AI frameworks', TensorFlow: 'AI frameworks',
}

interface SkillTile {
  label: string
  jobs?: number
  children?: SkillTile[]
}

export function skillTreemap(skills: SkillCount[]) {
  const groups = new Map<string, SkillCount[]>()
  for (const skill of skills) {
    const category = categories[skill.label] ?? 'Languages and data'
    const group = groups.get(category) ?? []
    group.push(skill)
    groups.set(category, group)
  }
  const root = hierarchy<SkillTile>({
    label: 'Skills',
    children: [...groups].map(([label, children]) => ({ label, children })),
  }).sum(({ jobs }) => jobs ?? 0)
    .sort((a, b) => (b.value ?? 0) - (a.value ?? 0))

  return treemap<SkillTile>().size([480, 260]).paddingInner(2).paddingOuter(2)
    .paddingTop((node) => node.depth === 1 ? 18 : 2)(root)
}

export function skillPoint(index: number, total: number, radius: number) {
  const angle = 2 * Math.PI * index / total - Math.PI / 2
  return { x: 240 + radius * Math.cos(angle), y: 145 + radius * Math.sin(angle) }
}

export function skillJobsUrl(filters: Record<string, string>) {
  return '/?' + new URLSearchParams(filters)
}
