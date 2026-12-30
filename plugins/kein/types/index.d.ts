export type Hud = {
  model: string
  effort: string
  folder: string
  branch: string
  context: number | null
  windows: { label: string; percent: number; resetsAt: number | null }[]
  /** Time in minutes, to redraw the time left */
  minute: number
}

declare module 'claude-code' {
  interface PluginState {
    'kein': { hud: Hud | null; effort: string }
  }
}
