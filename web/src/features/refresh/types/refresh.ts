interface RefreshProvider {
  status: string
  observations: number
  retry_at: string | null
  reason: string | null
}

export interface RefreshRun {
  id: string
  status: 'running' | 'linking' | 'completed' | 'partial' | 'failed'
  providers: Record<string, RefreshProvider>
}

export interface RefreshStatus {
  run: RefreshRun | null
}
