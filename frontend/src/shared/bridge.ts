import { computed, inject, provide, ref, type InjectionKey } from 'vue'
import type {
  PluginPanelConfig,
  PluginPanelContext,
  PluginPanelRequestResult,
  PluginPanelValue,
} from '@auto-mas/host'

export type Value = PluginPanelValue
export type Option = { label: string; value: string }
export type Config = PluginPanelConfig
export type HostPluginPanelContext = PluginPanelContext

const panelKey: InjectionKey<ReturnType<typeof createPanel>> = Symbol()

function createPanel(host: HostPluginPanelContext) {
  const working = ref(false)
  const error = ref('')

  const config = computed<Config>(() => host.values.value ?? {})
  const isSetup = computed(() => host.target.kind === 'setup')
  const localeCode = computed(() => host.locale.value)
  const revision = computed(() => host.configRevision.value)
  const disabled = computed(() => host.locked.value || host.busy.value || working.value)

  function t(key: string, params: Record<string, string | number> = {}) {
    // 依赖 localeCode 保证语言切换时响应式刷新
    void localeCode.value
    const full = 'panel.' + key
    const translated = host.t(full, Object.keys(params).length ? params : undefined)
    return translated && translated !== full ? translated : key
  }

  function report(cause: unknown) {
    const message = cause instanceof Error ? cause.message : String(cause)
    error.value = message
    host.notify('error', message)
  }

  async function request<T>(method: string, path: string, body?: object): Promise<T> {
    const result = (await host.request(method, path, body)) as PluginPanelRequestResult<T>
    if (!result.ok || (result.data?.code !== undefined && result.data.code !== 200)) {
      const message = result.data?.message || result.data?.detail
      throw new Error(
        typeof message === 'string' ? message : t('requestFailed', { status: result.status })
      )
    }
    return result.data
  }

  function ids() {
    const { scriptId, userId } = host.target
    return userId ? { scriptId: scriptId!, userId } : { scriptId: scriptId! }
  }

  function get<T>(path: string, query: Record<string, string | number | undefined> = {}) {
    const params = new URLSearchParams()
    for (const [key, value] of Object.entries({ ...ids(), ...query })) {
      if (value !== undefined) params.set(key, String(value))
    }
    return request<T>('GET', `/zzzod/${path}?${params}`)
  }

  function post<T>(path: string, fields: object = {}) {
    return request<T>('POST', '/zzzod/' + path, { ...ids(), ...fields })
  }

  function context<T>() {
    const { scriptId, userId } = ids()
    return request<T>(
      'GET',
      userId ? `/editor/user/${scriptId}/${userId}` : `/editor/script/${scriptId}`
    )
  }

  // 槽位管理恢复快照时需要读取当前托管脚本下的账号列表。
  function scriptContext<T>() {
    return request<T>('GET', `/editor/script/${host.target.scriptId!}`)
  }

  async function run(operation: () => Promise<void>) {
    if (working.value) return
    error.value = ''
    working.value = true
    try {
      await operation()
    } catch (cause) {
      report(cause)
    } finally {
      working.value = false
    }
  }

  async function save(
    group: string,
    field: string,
    value: Value,
    phase: 'draft' | 'commit' = 'commit'
  ) {
    const result = await host.saveConfig([{ group, field, value }], phase)
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  }

  function fieldError(group: string, field: string) {
    return host.fieldErrors.value[`${group}.${field}`]
  }

  async function pickExe() {
    const result = await host.pickPath({
      mode: 'file',
      filters: [{ name: '*.exe', extensions: ['exe'] }],
    })
    if (result.code) throw new Error(t('pickerUnavailable'))
    if (result.path && result.path.split(/[\\/]/).pop()?.toLowerCase() !== 'zenlesszonezero.exe') {
      throw new Error(t('pickGameExe'))
    }
    return result.path ?? undefined
  }

  async function pickFolder() {
    const result = await host.pickPath({ mode: 'folder' })
    if (result.code) throw new Error(t('pickerUnavailable'))
    return result.path ?? undefined
  }

  async function confirm(message: string, danger = false) {
    return (await host.confirm({ message, danger })).confirmed
  }

  function notify(severity: 'info' | 'success' | 'warning' | 'error', message: string) {
    host.notify(severity, message)
  }

  function openRestoreModal() {
    host.openRestoreModal?.()
  }

  function startNativeSession() {
    return host.startNativeSession?.()
  }

  function onConfigReloaded(listener: (revision: number) => void) {
    return host.onConfigReloaded(listener)
  }

  return {
    host,
    config,
    isSetup,
    locale: localeCode,
    disabled,
    working,
    error,
    revision,
    t,
    report,
    get,
    post,
    context,
    scriptContext,
    run,
    save,
    fieldError,
    pickExe,
    pickFolder,
    confirm,
    notify,
    openRestoreModal,
    startNativeSession,
    onConfigReloaded,
  }
}

export function providePanel(host: HostPluginPanelContext) {
  const panel = createPanel(host)
  provide(panelKey, panel)
  return panel
}

export function usePanel() {
  return inject(panelKey)!
}
