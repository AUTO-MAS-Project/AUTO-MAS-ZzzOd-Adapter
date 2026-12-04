import assert from 'node:assert/strict'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { createTaskSettingsSaves } from '../src/features/user/taskSettingsSaves.ts'

// Reuse the host's Vue Router when available, with a minimal fallback for standalone checkouts.
function createTestRouter() {
  try {
    const hostFrontend = process.env.AUTO_MAS_FRONTEND ??
      fileURLToPath(new URL('../../../../AUTO-MAS/frontend/', import.meta.url))
    const requireHost = createRequire(resolve(hostFrontend, 'package.json'))
    const { createMemoryHistory, createRouter } = requireHost('vue-router')
    return createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: '/account', component: {} },
        { path: '/scripts', component: {} },
      ],
    })
  } catch {
    const currentRoute = { value: { path: '/' } }
    const resolveGuards = []
    const afterHooks = []
    return {
      currentRoute,
      beforeResolve(guard) {
        resolveGuards.push(guard)
        return () => {}
      },
      afterEach(hook) {
        afterHooks.push(hook)
      },
      async push(path) {
        const from = currentRoute.value
        for (const guard of resolveGuards) {
          if ((await guard()) === false) return new Error('Navigation aborted')
        }
        currentRoute.value = { path }
        for (const hook of afterHooks) hook(currentRoute.value, from, undefined)
      },
    }
  }
}

for (const closePopoverFirst of [true, false]) {
  test(`navigation waits for both writes (popover closes first: ${closePopoverFirst})`, {
    timeout: 3000,
  }, async t => {
    t.mock.timers.enable({ apis: ['setTimeout'] })
    const directory = await mkdtemp(join(tmpdir(), 'zzzod-task-settings-'))
    t.after(() => rm(directory, { recursive: true, force: true }))
    const path = join(directory, 'task.json')
    const router = createTestRouter()
    await router.push('/account')

    const requests = new AbortController()
    const firstSent = Promise.withResolvers()
    const finishFirst = Promise.withResolvers()
    const secondSent = Promise.withResolvers()
    const finishSecond = Promise.withResolvers()
    const guardEntered = Promise.withResolvers()
    const sent = []
    const errors = []
    const target = { appId: 'task', instanceIdx: 2 }
    const queue = createTaskSettingsSaves(async patch => {
      sent.push(patch)
      if (sent.length === 1) {
        firstSent.resolve()
        await finishFirst.promise
      } else {
        secondSent.resolve()
        await finishSecond.promise
      }
      requests.signal.throwIfAborted()
      const previous = sent.length === 1 ? {} : JSON.parse(await readFile(path, 'utf8'))
      await writeFile(path, JSON.stringify({ ...previous, ...patch.values }), {
        signal: requests.signal,
      })
    }, error => errors.push(error))

    router.beforeResolve(() => {
      guardEntered.resolve()
      return queue.flushAll()
    })
    router.afterEach((to, _from, failure) => {
      if (to.path === '/scripts' && !failure) requests.abort()
    })

    queue.change(target, 'enabled', true, false)
    await firstSent.promise
    queue.change(target, 'count', 3, true)
    queue.change(target, 'count', 7, true)
    if (closePopoverFirst) void queue.flush(target)

    const navigation = router.push('/scripts')
    await guardEntered.promise
    await new Promise(setImmediate)
    assert.equal(router.currentRoute.value.path, '/account')
    assert.equal(requests.signal.aborted, false)
    assert.deepEqual(sent, [{ target, values: { enabled: true } }])

    finishFirst.resolve()
    await secondSent.promise
    assert.equal(router.currentRoute.value.path, '/account')
    assert.equal(requests.signal.aborted, false)
    assert.deepEqual(sent[1], { target, values: { count: 7 } })

    finishSecond.resolve()
    assert.equal(await navigation, undefined)
    assert.equal(router.currentRoute.value.path, '/scripts')
    assert.equal(requests.signal.aborted, true)
    assert.deepEqual(JSON.parse(await readFile(path, 'utf8')), { enabled: true, count: 7 })
    assert.deepEqual(errors, [])
  })
}

test('failed writes remain available for retry with the latest edits', async () => {
  const target = { appId: 'task' }
  const sent = []
  const errors = []
  const queue = createTaskSettingsSaves(async patch => {
    sent.push(patch.values)
    if (sent.length === 1) throw new Error('save failed')
  }, error => errors.push(error.message))

  queue.change(target, 'enabled', true, false)
  assert.equal(await queue.flushAll(), false)
  assert.deepEqual(queue.unsaved(target), { enabled: true })
  queue.change(target, 'enabled', false, false)
  queue.change(target, 'count', 4, true)
  assert.equal(await queue.flushAll(), true)
  assert.deepEqual(sent, [{ enabled: true }, { enabled: false, count: 4 }])
  assert.deepEqual(errors, ['save failed'])
  assert.equal(queue.unsaved(target), undefined)
})
