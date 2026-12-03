import type { PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from './panelLabels'

export async function pickGameExecutable(panel: PluginPanelContext) {
  const result = await panel.pickPath({
    mode: 'file',
    filters: [{ name: '*.exe', extensions: ['exe'] }],
  })
  if (result.code) throw new Error(translatePanelLabel(panel, 'pickerUnavailable'))
  if (result.path && result.path.split(/[\\/]/).pop()?.toLowerCase() !== 'zenlesszonezero.exe') {
    throw new Error(translatePanelLabel(panel, 'pickGameExe'))
  }
  return result.path ?? undefined
}
