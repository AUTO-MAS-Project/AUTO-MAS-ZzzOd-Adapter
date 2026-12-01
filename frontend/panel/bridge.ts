import { computed, inject, provide, ref, type ComputedRef, type InjectionKey } from 'vue'
import locale from '../../src/zzzod_adapter/i18n/zh-CN.json'

export type Value = string | number | boolean | null
export type Option = { label: string; value: string }
export type Config = Record<string, Record<string, Value>>
export type Target = {
  kind: 'script' | 'setup' | 'user' | 'plan' | 'settings' | 'notification' | 'tools'
  scriptId: string | null
  userId: string | null
  planId: string | null
  configUid: string
}
export type Method = 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH'
export type Change = { group: string; field: string; value: Value }
export type Reply<T> = {
  ok: boolean
  status: number
  data: T & { code?: number; message?: string; detail?: string }
}

export interface HostPluginPanelContext {
  readonly target: Target
  readonly surface: Target['kind']
  readonly locale: ComputedRef<string>
  readonly locked: ComputedRef<boolean>
  readonly busy: ComputedRef<boolean>
  readonly values: ComputedRef<Config>
  readonly fieldErrors: ComputedRef<Record<string, string>>
  readonly configRevision: ComputedRef<number>
  t: (key: string, params?: Record<string, unknown>) => string
  request: (method: string, path: string, body?: unknown) => Promise<Reply<unknown>>
  saveConfig: (
    changes: Change[],
    phase?: 'draft' | 'commit'
  ) => Promise<{ ok: boolean; code?: string; message?: string }>
  pickPath: (options: {
    mode: 'file' | 'folder'
    title?: string
    defaultPath?: string
    filters?: Array<{ name: string; extensions: string[] }>
  }) => Promise<{ cancelled?: boolean; path?: string | null; ok?: boolean; code?: string }>
  confirm: (options: {
    title?: string
    message: string
    danger?: boolean
  }) => Promise<{ confirmed: boolean }>
  notify: (severity: 'info' | 'success' | 'warning' | 'error', message: string) => void
  onConfigReloaded: (listener: (revision: number) => void) => () => void
}

const namespace = 'plugins.zzzod_adapter.'
const fallback: Record<string, string> = locale
const panelKey: InjectionKey<ReturnType<typeof createPanel>> = Symbol()

function createPanel(host: HostPluginPanelContext) {
  const working = ref(false)
  const error = ref('')

  const config = computed<Config>(() => host.values.value ?? {})
  const localeCode = computed(() => host.locale.value)
  const revision = computed(() => host.configRevision.value)
  const disabled = computed(() => host.locked.value || host.busy.value || working.value)

  function t(key: string, params: Record<string, string | number> = {}) {
    // 依赖 localeCode 保证语言切换时响应式刷新
    void localeCode.value
    const full = 'panel.' + key
    const translated = host.t(full, Object.keys(params).length ? params : undefined)
    if (translated && translated !== full) return translated
    return (fallback[namespace + full] ?? key).replace(/\{(\w+)\}/g, (token, name: string) =>
      String(params[name] ?? token)
    )
  }

  function report(cause: unknown) {
    const message = cause instanceof Error ? cause.message : String(cause)
    error.value = message
    host.notify('error', message)
  }

  async function request<T>(method: Method, path: string, body?: object): Promise<T> {
    const result = (await host.request(method, path, body)) as Reply<T>
    if (!result.ok || (result.data?.code !== undefined && result.data.code !== 200)) {
      const message = result.data?.message || result.data?.detail
      throw new Error(typeof message === 'string' ? message : `HTTP ${result.status}`)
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

  async function save(group: string, field: string, value: Value) {
    const result = await host.saveConfig([{ group, field, value }], 'commit')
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

  async function confirm(message: string, danger = false) {
    return (await host.confirm({ message, danger })).confirmed
  }

  function notify(severity: 'info' | 'success' | 'warning' | 'error', message: string) {
    host.notify(severity, message)
  }

  return {
    host,
    config,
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
    run,
    save,
    fieldError,
    pickExe,
    confirm,
    notify,
  }
}

export type Panel = ReturnType<typeof createPanel>

export function providePanel(host: HostPluginPanelContext) {
  const panel = createPanel(host)
  provide(panelKey, panel)
  return panel
}

export function usePanel() {
  return inject(panelKey)!
}
