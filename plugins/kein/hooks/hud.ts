// One status line with model, folder and branch, context and usage. Off by default; the `hud` setting turns it on.
//
// The `statusLine` setting holds only one program, and terminal apps sometimes take it. Instead of competing for it, draw on Claude Code's status line directly.
// A line another program already prints is kept, with this one added above it.
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, SessionRateLimit } from 'claude-code'

import type { Hud } from '../types'

const hud = atom({ plugin: 'kein', key: 'hud' } as const, null)
const effort = atom({ plugin: 'kein', key: 'effort' } as const, '')

const LABELS: Record<string, string> = { five_hour: '5h', seven_day: 'wk' }
const COLORS = { dim: 2, red: 31, green: 32, yellow: 33, magenta: 35, cyan: 36, blue: 94, pink: 95 }
const paint = (text: string, color: keyof typeof COLORS) => `\x1b[${COLORS[color]}m${text}\x1b[0m`

/** `claude-opus-5-6[1m]` is `Opus 5.6 1m`. Unknown formats stay as they are. */
function named(id: string) {
  const [, family, major, minor, size] = /^claude-([a-z]+)-(\d+)(?:-(\d{1,2}))?(?:-\d{8})?(?:\[(\w+)\])?$/.exec(id) ?? []
  return family ? `${family[0]!.toUpperCase()}${family.slice(1)} ${[major, minor].filter(Boolean).join('.')}${size ? ` ${size}` : ''}` : id
}

function left(resetsAt: number | null, minute: number) {
  const minutes = resetsAt === null ? 0 : Math.ceil(resetsAt / 60_000) - minute
  if (minutes <= 0) return ''
  if (minutes < 60) return `${minutes}m`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return minutes % 60 ? `${hours}h ${minutes % 60}m` : `${hours}h`
  return hours % 24 ? `${Math.floor(hours / 24)}d ${hours % 24}h` : `${hours / 24}d`
}

export function line(h: Hud) {
  const parts = [paint(`[${[h.model, h.effort].filter(Boolean).join(' ')}]`, 'cyan')]
  parts.push(paint(h.folder, 'yellow') + (h.branch ? ` ${paint('git:(', 'magenta')}${paint(h.branch, 'cyan')}${paint(')', 'magenta')}` : ''))
  if (h.context !== null) parts.push(`ctx ${paint(`${h.context}%`, h.context >= 85 ? 'red' : h.context >= 70 ? 'yellow' : 'green')}`)
  for (const w of h.windows) {
    const rest = left(w.resetsAt, h.minute)
    parts.push(`${paint(w.label, 'dim')} ${paint(`${w.percent}%`, w.percent >= 90 ? 'red' : w.percent >= 75 ? 'pink' : 'blue')}${rest ? ` ${paint(`(${rest})`, 'dim')}` : ''}`)
  }
  return parts.join(' | ')
}

/** `main`, `main*` with changed files, empty if not a repository or slow. */
async function branch($: EngineInterface, cwd: string) {
  try {
    const { exitCode, stdout } = await $.process.run(['git', '--no-optional-locks', 'status', '--porcelain=v2', '--branch'], { cwd, timeoutMs: 1500 })
    if (exitCode) return ''
    const head = /^# branch\.head (.*)$/m.exec(stdout)?.[1] ?? ''
    const name = head === '(detached)' ? (/^# branch\.oid (\w{7})/m.exec(stdout)?.[1] ?? '') : head
    return name && /^[^#]/m.test(stdout) ? `${name}*` : name
  } catch {
    return ''
  }
}

async function refresh($: EngineInterface) {
  const [cwd, usage, model, now, level] = await Promise.all([$.session.cwd(), $.session.usage(), $.session.model(), $.clock.now(), read($, effort)])
  const next: Hud = {
    model: named(model),
    effort: level, // the real value is unknown before the first request, so left empty
    folder: cwd.split(/[\\/]/).filter(Boolean).pop() ?? cwd,
    branch: await branch($, cwd),
    context: usage.context.percent ?? null,
    windows: usage.rateLimits.filter(w => w.kind in LABELS).map(w => ({ label: LABELS[w.kind]!, percent: Math.round(w.percentUsed), resetsAt: w.resetsAt ? Date.parse(w.resetsAt) : null })),
    minute: Math.floor(now / 60_000),
  }
  if (JSON.stringify(await read($, hud)) !== JSON.stringify(next)) await update($, hud, () => next) // no redraw if unchanged
}

/** Append a line each time usage rises. A quiet session holds old values, so only values above the last written one are recorded. */
async function log($: EngineInterface, file: string, limits: readonly SessionRateLimit[]) {
  const path = file.startsWith('~/') ? `${await $.env.get('HOME')}${file.slice(1)}` : file
  if (!path.startsWith('/')) return
  type Window = { used_percentage: number; resets_at: number | null }
  const last: Record<string, Window> = await $.fs.read(`${path}.last`).then(JSON.parse).catch(() => ({}))
  const moved: Record<string, Window> = {}
  for (const w of limits) {
    const seen = last[w.kind]
    const now = { used_percentage: w.percentUsed, resets_at: w.resetsAt ? Math.round(Date.parse(w.resetsAt) / 1000) : null }
    const isLater = (now.resets_at ?? 0) - (seen?.resets_at ?? 0)
    if (!seen || isLater > 60 || (Math.abs(isLater) <= 60 && now.used_percentage > seen.used_percentage)) moved[w.kind] = now
  }
  if (!Object.keys(moved).length) return
  await $.fs.write(`${path}.last`, JSON.stringify({ ...last, ...moved }))
  const ts = new Date(await $.clock.now()).toISOString().replace(/\.\d+Z$/, 'Z')
  const row = JSON.stringify({ model: await $.session.model(), session_id: await $.session.id(), ts, windows: moved })
  await $.process.run(['sh', '-c', 'cat >> "$1"', 'sh', path], { stdin: `${row}\n` })
}

export const register: Register = (on, options) => {
  const file = typeof options.usage_log === 'string' ? options.usage_log.trim() : ''
  const isShown = options.hud === true
  if (!isShown && !file) return

  on('session.measure', async ($, e, next) => {
    if (file && e.changed.includes('rateLimits')) await log($, file, e.rateLimits).catch(() => undefined) // draw the status line even if logging fails
    if (isShown) await refresh($)
    return next(e)
  })
  if (!isShown) return

  on('session.start', async ($, e, next) => {
    if (e.isInteractive) {
      await refresh($)
      $.clock.every(15_000, () => void refresh($)) // branch changed elsewhere, and time left
    }
    return next(e)
  })
  on('turn.step', async function* ($, e, next) {
    const level = e.effort === undefined ? '' : String(e.effort)
    if (!e.agentId && level !== (await read($, effort))) {
      await update($, effort, () => level)
      await refresh($)
    }
    return yield* next(e)
  })
  on('turn.complete', async ($, e, next) => {
    await refresh($)
    return next(e)
  })
  on('ui.render', { component: 'StatusLine' }, async ($, e, next) => {
    const now = await read($, hud)
    if (!now) return next(e)
    return next({ ...e, props: { ...e.props, text: [line(now), e.props.text].filter(Boolean).join('\n') } })
  })
}
