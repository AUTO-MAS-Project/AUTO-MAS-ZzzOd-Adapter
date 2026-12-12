import type { PluginPanelContext } from '@auto-mas/host'

export function translatePanelLabel(
  panel: PluginPanelContext,
  key: string,
  params?: Record<string, string | number>
) {
  const full = 'panel.' + key
  const translated = panel.t(full, params)
  return translated && translated !== full ? translated : key
}
