import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'

const NOW = Date.parse('2026-12-24T12:00:00Z')
const LINE = { plugin: 'kein-beta', surface: 'terminal', component: 'StatusLine', props: { text: null, isManaged: false, isWorking: false, maxRows: 5, columns: 120 } } as const
const LIMITS = [{ kind: 'five_hour', percentUsed: 41.2, resetsAt: '2026-12-24T14:30:00Z' }, { kind: 'seven_day', percentUsed: 91, resetsAt: '2026-12-26T20:00:00Z' }]
const plain = (text: unknown) => String(text).replace(/\x1b\[\d+m/g, '')

/** 엔진을 대신하는 답. `git`은 status의 출력이다. */
function engine(on: On, git = '# branch.oid abcdef1234\n# branch.head main\n1 .M N... a\n') {
  const drawn: unknown[] = [], ran: { argv: readonly string[]; stdin?: string }[] = [], files: Record<string, string> = {}
  mock.clock(on, { now: NOW })
  mock.env(on, { HOME: '/home/u' })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('session.cwd', () => ({ value: '/work/shop' }))
  on('session.model', () => ({ value: 'claude-opus-5-6[1m]' }))
  on('session.id', () => ({ value: 's1' }))
  on('session.usage', () => ({ value: { startedAt: 0, context: { window: 100, percent: 72 }, rateLimits: LIMITS } }))
  on('process.run', (_, e) => {
    ran.push({ argv: e.argv, stdin: e.init?.stdin })
    return { value: { exitCode: git ? 0 : 128, stdout: git, stderr: '', isStdoutTruncated: false, isStderrTruncated: false } }
  })
  on('fs.read', (_, e) => {
    if (!(e.path in files)) throw new Error('ENOENT')
    return { value: files[e.path]! }
  })
  on('fs.write', (_, e) => {
    files[e.path] = e.text
    return { value: undefined }
  })
  on('ui.render', { component: 'StatusLine' }, ($, e) => {
    drawn.push(e.props.text)
    const { Text } = $.ui.resolve(e)
    return <Text>{plain(e.props.text ?? '(없음)')}</Text>
  })
  return { drawn, ran, files }
}

const START = { cwd: '/work/shop', surface: 'terminal', isInteractive: true } as const

test('한 줄에 모두 보여 준다', { options: { hud: true } }, async ($, on) => {
  const { drawn } = engine(on)
  await $.session.start(START)
  const ui = await $.ui.mount(LINE)
  expect(plain(drawn.at(-1))).toBe('[Opus 5.6 1m] | shop git:(main*) | ctx 72% | 5h 41% (2h 30m) | wk 91% (2d 8h)')
  await ui.unmount()
})

test('다른 상태줄을 지우지 않고 그 위에 더한다', { options: { hud: true } }, async ($, on) => {
  const { drawn } = engine(on, '')
  await $.session.start(START)
  const ui = await $.ui.mount({ ...LINE, props: { ...LINE.props, text: '내 상태줄' } })
  expect(plain(drawn.at(-1)).split('\n')).toEqual(['[Opus 5.6 1m] | shop | ctx 72% | 5h 41% (2h 30m) | wk 91% (2d 8h)', '내 상태줄'])
  await ui.unmount()
})

test('켜지 않으면 아무것도 바꾸지 않는다', async ($, on) => {
  const { drawn, ran } = engine(on)
  await $.session.start(START)
  const ui = await $.ui.mount({ ...LINE, props: { ...LINE.props, text: '내 상태줄' } })
  expect(drawn).toEqual(['내 상태줄'])
  expect(ran.length).toBe(0)
  await ui.unmount()
})

test('사용량은 오른 것만 기록한다', { options: { usage_log: '~/usage.jsonl' } }, async ($, on) => {
  const { ran, files } = engine(on)
  on('session.measure', (_, e) => ({ changed: e.changed }))
  const measure = (rateLimits: typeof LIMITS) => $.session.measure({ context: { window: 100 }, rateLimits, changed: ['rateLimits'] })
  await measure(LIMITS)
  await measure(LIMITS.map(w => ({ ...w, percentUsed: w.percentUsed - 5 }))) // 조용하던 세션의 옛 값
  await measure(LIMITS.map(w => (w.kind === 'seven_day' ? { ...w, percentUsed: 92 } : w)))
  await measure([{ kind: 'five_hour', percentUsed: 1, resetsAt: '2026-12-24T19:30:00Z' }]) // 새 창
  expect(ran.map(r => JSON.parse(r.stdin!).windows)).toEqual([
    { five_hour: { used_percentage: 41.2, resets_at: 1798122600 }, seven_day: { used_percentage: 91, resets_at: 1798315200 } },
    { seven_day: { used_percentage: 92, resets_at: 1798315200 } },
    { five_hour: { used_percentage: 1, resets_at: 1798140600 } },
  ])
  expect(ran[0]!.argv.at(-1)).toBe('/home/u/usage.jsonl')
  expect(Object.keys(files)).toEqual(['/home/u/usage.jsonl.last'])
})
