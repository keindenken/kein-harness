export type Hud = {
  model: string
  effort: string
  folder: string
  branch: string
  context: number | null
  windows: { label: string; percent: number; resetsAt: number | null }[]
  /** 남은 시간을 다시 그리기 위한 분 단위 시각 */
  minute: number
}

declare module 'claude-code' {
  interface PluginState {
    'kein-beta': { hud: Hud | null; effort: string }
  }
}
