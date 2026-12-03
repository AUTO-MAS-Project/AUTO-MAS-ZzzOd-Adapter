import type { PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from './panelLabels'

export type ZzzOdRequestError<T = unknown> = Error & {
  code?: number
  status?: number
  data?: T
}

export function zzzodRequests(panel: PluginPanelContext) {
  async function request<T>(method: string, path: string, body?: object): Promise<T> {
    const result = await panel.request<T>(method, path, body)
    if (!result.ok || (result.data?.code !== undefined && result.data.code !== 200)) {
      const message = result.data?.message || result.data?.detail
      const err = new Error(
        typeof message === 'string'
          ? message
          : translatePanelLabel(panel, 'requestFailed', { status: result.status })
      ) as ZzzOdRequestError<T>
      err.code = result.data?.code
      err.status = result.status
      err.data = result.data
      throw err
    }
    return result.data
  }

  function ids() {
    const { scriptId, userId } = panel.target
    if (!scriptId) throw new Error('Missing ZZZ-OD script target')
    return userId ? { scriptId, userId } : { scriptId }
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

  // 用户面板只读账号配置，安装目录属于托管。
  function userInstallation() {
    const { scriptId, userId } = ids()
    if (!userId) throw new Error('Missing ZZZ-OD user target')
    return request<{ rootPath: string }>('GET', `/editor/user/${scriptId}/${userId}`)
  }

  // 子页可能从账号页打开（此时 target 是 user），但脚本级数据仍按 scriptId 读取。
  function scriptContext<T>() {
    return request<T>('GET', `/editor/script/${ids().scriptId}`)
  }

  return { get, post, userInstallation, scriptContext }
}
