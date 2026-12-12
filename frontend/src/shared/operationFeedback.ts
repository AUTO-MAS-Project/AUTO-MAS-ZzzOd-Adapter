import { computed, ref, type InjectionKey } from 'vue'
import type { PluginPanelContext } from '@auto-mas/host'

export const operationFeedbackKey: InjectionKey<ReturnType<typeof createOperationFeedback>> =
  Symbol('zzzodOperationFeedback')

export function createOperationFeedback(notify: PluginPanelContext['notify']) {
  const active = ref(0)
  const working = computed(() => active.value > 0)
  const error = ref('')

  function report(cause: unknown) {
    const message = cause instanceof Error ? cause.message : String(cause)
    error.value = message
    notify('error', message)
  }

  async function run(operation: () => Promise<void>) {
    active.value++
    error.value = ''
    try {
      await operation()
    } catch (cause) {
      report(cause)
    } finally {
      active.value--
    }
  }

  return { working, error, report, run }
}
