import { ref, type InjectionKey } from 'vue'
import type { Value } from '../../shared/types'

type Target = { appId: string; instanceIdx?: number }
type Patch = { target: Target; values: Record<string, Value> }
type Batch = Patch & { timer?: ReturnType<typeof setTimeout> }

export const taskSettingsSavesKey: InjectionKey<ReturnType<typeof createTaskSettingsSaves>> =
  Symbol('zzzodTaskSettingsSaves')

function keyFor({ appId, instanceIdx }: Target) {
  return JSON.stringify([appId, instanceIdx])
}

export function createTaskSettingsSaves(
  save: (patch: Patch) => Promise<unknown>,
  report: (cause: unknown) => void,
) {
  const pending = new Map<string, Batch>()
  const failed = new Map<string, Patch>()
  const saving = ref(false)
  let running: Promise<void> | undefined

  function drain() {
    running ??= Promise.resolve().then(async () => {
      try {
        for (;;) {
          const ready = [...pending].find(([, batch]) => batch.timer === undefined)
          if (!ready) break
          const [key, batch] = ready
          const { target, values } = batch
          const patch = { target, values: { ...failed.get(key)?.values, ...values } }
          pending.delete(key)
          try {
            await save(patch)
            failed.delete(key)
          } catch (cause) {
            failed.set(key, patch)
            report(cause)
          }
        }
      } finally {
        running = undefined
        saving.value = pending.size > 0
      }
    })
    return running
  }

  function flush(target: Target) {
    const batch = pending.get(keyFor(target))
    if (!batch) return running
    clearTimeout(batch.timer)
    batch.timer = undefined
    return drain()
  }

  function change(target: Target, field: string, value: Value, debounce: boolean) {
    const key = keyFor(target)
    const batch = pending.get(key) ?? { target, values: {} }
    // An already queued write can absorb later edits without delaying the request.
    const ready = pending.has(key) && batch.timer === undefined
    batch.values[field] = value
    pending.set(key, batch)
    saving.value = true
    if (debounce && !ready) {
      clearTimeout(batch.timer)
      batch.timer = setTimeout(() => { void flush(target) }, 350)
    } else {
      void flush(target)
    }
  }

  async function flushAll() {
    // Retry failed patches once per leave attempt. Later edits take precedence.
    for (const [key, patch] of failed) {
      if (!pending.has(key)) pending.set(key, patch)
    }
    while (pending.size || running) {
      for (const batch of pending.values()) void flush(batch.target)
      saving.value = true
      await running
    }
    return failed.size === 0
  }

  function unsaved(target: Target) {
    return failed.get(keyFor(target))?.values
  }

  return { saving, change, flush, flushAll, unsaved }
}
