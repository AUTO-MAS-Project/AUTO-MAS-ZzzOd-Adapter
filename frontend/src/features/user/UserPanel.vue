<script setup lang="ts">
import { computed, getCurrentInstance, onScopeDispose, provide, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { QuestionCircleOutlined, SettingOutlined } from '@ant-design/icons-vue'
import { BasicInfoBlock, ConfigSourceBlock, NotifyBlock, ScriptHooksBlock } from '@auto-mas/blocks'
import { FieldLabelWithHint, NoData, SectionCard } from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import type { Value, Option } from '../../shared/types'
import { createOperationFeedback, operationFeedbackKey } from '../../shared/operationFeedback'
import { zzzodRequests } from '../../shared/zzzodRequests'
import { selectPopupProps } from '../../shared/selectProps'
import type {
  CatalogItem,
  Instance,
  Launchers,
  NativeConfig,
  Task,
} from '../../shared/types'
import InstanceManager from './InstanceManager.vue'
import LaunchArgumentFields from './LaunchArgumentFields.vue'
import NativeAccountSection from './NativeAccountSection.vue'
import TaskBoard from './TaskBoard.vue'
import { createTaskSettingsSaves, taskSettingsSavesKey } from './taskSettingsSaves'
import TeamSettings from './TeamSettings.vue'
import UserGame from './UserGame.vue'

const props = defineProps<{ panel: PluginPanelContext }>()
const panel = usePanel(props.panel)
const { t: hostT } = useI18n()
const openConfigLabel = computed(() =>
  hostT('core.edit.openConfigWindow', {
    script: panel.scriptType?.value || panel.mount.pluginName,
  })
)

const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)
const feedback = createOperationFeedback(panel.notify)
provide(operationFeedbackKey, feedback)
const { working, error, run, report } = feedback
const leaving = ref(false)
const disabled = computed(() => panel.locked.value || panel.busy.value || working.value || leaving.value)
const config = panel.values
const revision = panel.configRevision
const { userInstallation, get, post } = zzzodRequests(panel)
const taskSaves = createTaskSettingsSaves(
  ({ target, values }) => post('app-config/save', { ...target, values }),
  report,
)
provide(taskSettingsSavesKey, taskSaves)
const { saving: savingTaskSettings } = taskSaves

// Vue Router exposes the installed router on the public component instance.
// A resolve guard also covers route updates that replace the account panel.
type RouterInstance = {
  $router?: { beforeResolve: (guard: () => Promise<boolean>) => () => void }
}
const router = (getCurrentInstance()?.proxy as RouterInstance | null | undefined)?.$router
let pendingLeave: Promise<boolean> | undefined
const removeLeaveGuard = router?.beforeResolve(() => {
  leaving.value = true
  pendingLeave ??= taskSaves.flushAll()
    .then(async saved => saved || (await panel.confirm({
      message: t('taskConfigLeaveUnsaved'),
      danger: true,
    })).confirmed)
    .catch(cause => {
      report(cause)
      return false
    })
    .finally(() => {
      leaving.value = false
      pendingLeave = undefined
    })
  return pendingLeave
})
onScopeDispose(() => removeLeaveGuard?.())

const scriptRoot = ref('')
let refreshVersion = 0
let instancesVersion = 0
let nativeVersion = 0
const instances = ref<Instance[]>([])
const launchers = ref<Launchers>()
const catalog = ref<CatalogItem[]>([])
const native = ref<NativeConfig>()
const nativeAccount = ref<Record<string, string>>({})
const loading = ref(true)
const nativeLoading = ref(false)
const nativeSaving = ref(false)
const importIdx = ref<string>()
const importLoading = ref(false)
const reloadHint = ref(false)
const importRevision = ref(0)
const launchArgsOpen = ref<string[]>([])

const nativeMode = computed(() => config.value.Info?.Base === 'native')
const hasRoot = computed(() => Boolean(scriptRoot.value))
const configModeOptions = computed(() => [
  {
    value: 'shared',
    title: t('configModeShared'),
    description: t('configModeSharedDesc'),
    icon: 'database',
    disabled: true,
    disabledReason: t('scriptModeDisabled'),
  },
  {
    value: 'independent',
    title: t('configModeIndependent'),
    description: t('configModeIndependentDesc'),
    icon: 'database',
  },
  {
    value: 'native',
    title: t('configModeNative'),
    description: t('configModeNativeDesc'),
    icon: 'setting',
  },
])
const configModeAlert = computed(() =>
  nativeMode.value ? t('configSourceDirectAlert') : t('configSourceUserAlert')
)
const taskDescription = computed(() => {
  const labels = {
    openConfig: openConfigLabel.value,
    management: hostT('core.edit.configurationManagement'),
  }
  return nativeMode.value
    ? t('directTasksDesc', labels)
    : t('oneDragonDesc', { ...labels, actions: hostT('core.edit.configSourceActions') })
})
const instanceOptions = computed<Option[]>(() =>
  instances.value.map(item => ({
    label: `${String(item.idx).padStart(2, '0')} - ${item.name}`,
    value: String(item.idx),
  }))
)
const importOptions = computed(() =>
  instanceOptions.value.filter(item => Number(item.value) !== native.value?.instanceIdx)
)
const selectedInstanceValue = computed(() => {
  const idx = native.value?.instanceIdx
  return idx === undefined ? undefined : String(idx)
})
const afterDoneOptions = computed(() => [
  { value: '无', label: t('afterDoneNone') },
  { value: '关闭游戏', label: t('afterDoneCloseGame') },
  { value: '关机', label: t('afterDoneShutdown') },
])
const instanceRunOptions = computed(() => [
  { value: '仅运行当前', label: t('instanceRunCurrent') },
  { value: '全部实例', label: t('instanceRunAll') },
])
const launchersUsable = computed(() => ({
  smart: Boolean(launchers.value?.original_available || launchers.value?.integrated_available),
  original: Boolean(launchers.value?.original_available),
  integrated: Boolean(launchers.value?.integrated_available),
}))
const launcherOptions = computed(() => [
  {
    label: t('launcherAuto'),
    value: '自动',
    disabled: !launchersUsable.value.smart,
    hint: t('launcherAutoHint'),
  },
  {
    label: t('launcherOriginal'),
    value: '原始',
    disabled: !launchersUsable.value.original,
    hint: t('launcherOriginalHint'),
  },
  {
    label: t('launcherIntegrated'),
    value: '集成',
    disabled: !launchersUsable.value.integrated,
    hint: t('launcherIntegratedHint'),
  },
])
const launchArgs = computed(() => native.value?.launchArgs ?? null)
const afterDoneValue = computed(() =>
  nativeMode.value ? String(native.value?.afterDone ?? '无') : String(config.value.OneDragon?.AfterDone ?? '关闭游戏')
)
const launchArgumentOn = computed(() =>
  nativeMode.value
    ? Boolean(launchArgs.value?.launch_argument)
    : Boolean(config.value.Game?.LaunchArgument)
)
const taskScope = computed(() =>
  JSON.stringify([
    scriptRoot.value,
    config.value.Info?.Base,
    native.value?.instanceIdx,
    importRevision.value,
  ])
)
const taskList = computed<Task[] | null>(() => {
  if (nativeMode.value) {
    return (native.value?.tasks ?? []).map(task => ({
      app_id: task.app_id,
      app_name: task.app_name,
      enabled: task.enabled,
      configurable: task.configurable,
      jump: task.jump,
    }))
  }
  let apps: { app_id: string; enabled: boolean }[]
  try {
    apps = JSON.parse(String(config.value.OneDragon?.AppList || '[]'))
  } catch (cause) {
    if (cause instanceof SyntaxError) return null
    throw cause
  }
  if (!Array.isArray(apps) || apps.some(item => typeof item?.app_id !== 'string')) return null
  const indexed = new Map(catalog.value.map(item => [item.app_id, item]))
  const saved = new Set(apps.map(item => item.app_id))
  return [
    ...catalog.value
      .filter(item => item.default_group && !saved.has(item.app_id))
      .map(item => ({
        app_id: item.app_id,
        app_name: item.app_name,
        enabled: false,
        configurable: item.configurable,
        jump: item.jump,
      })),
    ...apps.map(item => ({
      app_id: item.app_id,
      app_name: indexed.get(item.app_id)?.app_name ?? item.app_id,
      enabled: Boolean(item.enabled),
      configurable: indexed.get(item.app_id)?.configurable,
      jump: indexed.get(item.app_id)?.jump,
    })),
  ]
})

watch(launchArgumentOn, on => {
  launchArgsOpen.value = on ? ['launch-args'] : []
})

// 配置源切换（独立 <-> 原生）即时生效，无需重新打开页面。
watch(
  () => String(config.value.Info?.Base ?? ''),
  (base, previous) => {
    if (!hasRoot.value) return
    if (base === 'native' && previous !== 'native') {
      if (native.value) return
      void run(async () => {
        if (!instances.value.length) await loadInstances()
        const selected =
          instances.value.find(item => item.active)?.idx ?? instances.value[0]?.idx
        if (selected === undefined) {
          applyNative(undefined)
          return
        }
        await loadNative(selected)
      })
      return
    }
    if (base !== 'native' && previous === 'native') {
      nativeVersion++
      nativeLoading.value = false
      applyNative(undefined)
    }
  }
)

function selectLaunchArgsPanel(key: string | number | Array<string | number>) {
  launchArgsOpen.value = (Array.isArray(key) ? key : [key]).map(item => String(item))
}

function getNative(instanceIdx: number) {
  return get<NativeConfig>('native-config', { instanceIdx })
}

function applyNative(data: NativeConfig | undefined) {
  native.value = data
  const values: Record<string, string> = {}
  for (const field of data?.account ?? []) {
    if (field.value !== null) values[field.key] = field.value
  }
  nativeAccount.value = values
}

async function loadInstances() {
  const version = ++instancesVersion
  const [instanceData, launcherData, catalogData] = await Promise.all([
    get<{ data: Instance[] }>('instances'),
    get<Launchers>('launchers'),
    get<{ data: CatalogItem[] }>('catalog'),
  ])
  if (version !== instancesVersion) return
  instances.value = instanceData.data
  launchers.value = launcherData
  catalog.value = catalogData.data
}

async function loadNative(instanceIdx: number) {
  const version = ++nativeVersion
  nativeLoading.value = true
  try {
    const data = await getNative(instanceIdx)
    if (version === nativeVersion) applyNative(data)
  } finally {
    if (version === nativeVersion) nativeLoading.value = false
  }
}

async function refresh() {
  const version = ++refreshVersion
  loading.value = true
  try {
    const { rootPath } = await userInstallation()
    if (version !== refreshVersion) return
    scriptRoot.value = rootPath
    if (!rootPath) {
      instancesVersion++
      nativeVersion++
      nativeLoading.value = false
      instances.value = []
      catalog.value = []
      applyNative(undefined)
      reloadHint.value = false
      return
    }
    await loadInstances()
    if (version !== refreshVersion) return
    if (!nativeMode.value || !instances.value.length) {
      applyNative(undefined)
    } else {
      const selected = instances.value.find(item => item.active)?.idx ?? instances.value[0].idx
      await loadNative(selected)
    }
    if (version === refreshVersion) reloadHint.value = false
  } catch (cause) {
    if (version === refreshVersion) report(cause)
  } finally {
    if (version === refreshVersion) loading.value = false
  }
}

function selectInstance(next: unknown) {
  void run(() => loadNative(Number(next)))
}

async function updateInstances(items: Instance[], added?: number) {
  instances.value = items
  const selected =
    added ??
    items.find(item => item.idx === native.value?.instanceIdx)?.idx ??
    items.find(item => item.active)?.idx ??
    items[0]?.idx
  if (selected === undefined || selected === native.value?.instanceIdx) return
  await loadNative(selected)
}

function clearDeletedInstance(idx: number) {
  if (native.value?.instanceIdx === idx) applyNative(undefined)
}

function persistNative(patch: object) {
  const instanceIdx = native.value?.instanceIdx
  if (instanceIdx === undefined) return Promise.resolve()
  return post<NativeConfig>('native-config/save', { instanceIdx, ...patch }).then(applyNative)
}

function saveNative(patch: object) {
  void run(() => persistNative(patch))
}

function saveNativeAccount() {
  void run(async () => {
    nativeSaving.value = true
    try {
      await persistNative({
        account: { ...nativeAccount.value },
        tasks: (native.value?.tasks ?? []).map(task => ({
          app_id: task.app_id,
          enabled: task.enabled,
        })),
        instanceRun: native.value?.instanceRun,
        afterDone: native.value?.afterDone,
      })
      panel.notify('success', t('nativeSaved'))
    } finally {
      nativeSaving.value = false
    }
  })
}

function saveNativeLaunchField(key: string, value: string | boolean) {
  saveNative({ launchArgs: { ...(launchArgs.value ?? {}), [key]: value } })
}

function mergeNativeTasks(tasks: Task[]) {
  const existing = new Map((native.value?.tasks ?? []).map(task => [task.app_id, task]))
  return tasks.map(task => {
    const source = existing.get(task.app_id)
    return {
      app_id: task.app_id,
      app_name: task.app_name,
      enabled: task.enabled,
      default_group: source?.default_group ?? false,
      configurable: task.configurable ?? source?.configurable,
      jump: task.jump ?? source?.jump,
      priority: source?.priority ?? 0,
    }
  })
}

function saveTasks(tasks: Task[]) {
  const values = tasks.map(({ app_id, enabled }) => ({ app_id, enabled }))
  if (!nativeMode.value) {
    void run(async () => {
      const result = await panel.saveConfig([{ group: 'OneDragon', field: 'AppList', value: JSON.stringify(values) }], 'commit')
      if (!result.ok) throw new Error(result.message || t('saveFailed'))
    })
    return
  }
  if (!native.value) return
  native.value = { ...native.value, tasks: mergeNativeTasks(tasks) }
  saveNative({ tasks: values })
}

function setNativeAccountValue(key: string, value: string) {
  nativeAccount.value = { ...nativeAccount.value, [key]: value }
}

function saveGame(field: string, value: Value) {
  void run(async () => {
    const result = await panel.saveConfig([{ group: 'Game', field: field, value: value }], 'commit')
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  })
}

function saveGameScreenSize(value: string) {
  saveGame('ScreenSize', value)
}

function saveGameFullScreen(value: string) {
  saveGame('FullScreen', value)
}

function saveGamePopupWindow(value: boolean) {
  saveGame('PopupWindow', value)
}

function saveGameDx12(value: boolean) {
  saveGame('Dx12', value)
}

function saveGameMonitor(value: string) {
  saveGame('Monitor', value)
}

function saveGameAdvancedArguments(value: string) {
  saveGame('LaunchArgumentAdvance', value)
}

function saveAfterDone(next: unknown) {
  const value = String(next ?? '')
  if (nativeMode.value) {
    saveNative({ afterDone: value })
    return
  }
  void run(async () => {
    const result = await panel.saveConfig([{ group: 'OneDragon', field: 'AfterDone', value: value }], 'commit')
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  })
}

function saveInstanceRunMode(next: unknown) {
  const value = String(next ?? '')
  void run(async () => {
    await post('instances/run-mode', { instanceRun: value })
    if (native.value) native.value = { ...native.value, instanceRun: value }
  })
}

function saveLauncherMode(next: unknown) {
  void run(async () => {
    const result = await panel.saveConfig([{ group: 'Info', field: 'LauncherMode', value: String(next ?? '自动') }], 'commit')
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  })
}

function saveLaunchArgument(raw: unknown) {
  const value = Boolean(raw)
  if (nativeMode.value) {
    saveNativeLaunchField('launch_argument', value)
    return
  }
  void run(async () => {
    const result = await panel.saveConfig([{ group: 'Game', field: 'LaunchArgument', value: value }], 'commit')
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  })
}

function importConfig() {
  const source = importIdx.value
  if (source === undefined) return
  void run(async () => {
    if (!(await panel.confirm({ message: t('importConfirmDesc'), danger: true })).confirmed) return
    importLoading.value = true
    try {
      const previousRevision = revision.value
      await post('import', { instanceIdx: Number(source) })
      importIdx.value = undefined
      importRevision.value++
      reloadHint.value = revision.value === previousRevision
      await refresh()
      panel.notify('success', t('importSuccess'))
    } finally {
      importLoading.value = false
    }
  })
}

refresh()

// 宿主「配置恢复」成功后会回读配置：账号/原生数据都从后端重拉，避免旧表单值写回。
onScopeDispose(
  panel.onConfigReloaded(() => {
    void refresh()
  })
)
</script>

<template>
  <div class="zzzod-page">
    <a-alert v-if="error" type="error" show-icon closable :message="error" @close="error = ''" />

    <a-alert v-if="!hasRoot && !loading" type="info" show-icon :message="t('rootPathRequired')" />

    <BasicInfoBlock :panel="panel">
      <ConfigSourceBlock
        :panel="panel"
        embedded
        :show-actions="true"
        :show-quick-config="false"
        :options="configModeOptions"
        :alert-message="configModeAlert"
        :base-binding="{ group: 'Info', field: 'Base' }"
      />

      <template v-if="hasRoot">
        <a-form-item v-if="nativeMode">
          <a-tooltip :title="t('openNativeConfigHint')">
            <a-button
              type="primary"
              ghost
              :disabled="disabled || loading || nativeLoading || panel.nativeSessionActive?.value"
              :loading="panel.nativeSessionLoading?.value"
              @click="panel.startNativeSession?.()"
            >
              <template #icon><SettingOutlined /></template>
              {{ openConfigLabel }}
            </a-button>
          </a-tooltip>
        </a-form-item>
        <a-row :gutter="24">
          <a-col v-if="nativeMode" :xs="24" :md="12">
            <a-form-item>
              <template #label>
                <FieldLabelWithHint
                  :text="t('directInstanceRun')"
                  :hint="t('directInstanceRunHint')"
                  variant="form"
                />
              </template>
              <a-select
                v-bind="selectPopupProps"
                :value="native?.instanceRun ?? '全部实例'"
                :options="instanceRunOptions"
                size="large"
                style="width: 100%"
                :disabled="disabled || nativeLoading"
                @change="saveInstanceRunMode"
              />
            </a-form-item>
          </a-col>
          <a-col v-else :xs="24" :md="12">
            <a-form-item>
              <template #label>
                <FieldLabelWithHint
                  :text="t('quickImport')"
                  :hint="t('importConfigHint')"
                  variant="form"
                />
              </template>
              <a-space-compact block size="large">
                <a-select
                  v-bind="selectPopupProps"
                  v-model:value="importIdx"
                  class="zzzod-import-select"
                  :options="importOptions"
                  size="large"
                  :placeholder="t('importPlaceholder')"
                  :loading="loading"
                  :disabled="disabled"
                  allow-clear
                />
                <a-button
                  size="large"
                  :loading="importLoading"
                  :disabled="disabled || importIdx === undefined"
                  @click="importConfig"
                >
                  {{ t('import') }}
                </a-button>
              </a-space-compact>
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="12">
            <a-form-item>
              <template #label>
                <span class="zzzod-form-label">{{ t('launcherMode') }}</span>
              </template>
              <a-select
                v-bind="selectPopupProps"
                :value="String(config.Info?.LauncherMode ?? '自动')"
                size="large"
                style="width: 100%"
                :loading="loading"
                :disabled="disabled"
                :options="launcherOptions"
                @change="saveLauncherMode"
              >
                <template #option="{ label, hint }">
                  <a-tooltip :title="hint">
                    <span class="zzzod-launcher-option">{{ label }}</span>
                  </a-tooltip>
                </template>
              </a-select>
            </a-form-item>
          </a-col>
        </a-row>

        <template v-if="nativeMode">
          <InstanceManager :panel="panel"
            :instances="instances"
            :update-instances="updateInstances"
            :selected="native?.instanceIdx"
            :deleted="clearDeletedInstance"
            :disabled="loading"
          />

          <a-row :gutter="24">
            <a-col :xs="24" :md="12">
              <a-form-item>
                <template #label>
                  <FieldLabelWithHint
                    :text="t('directInstance')"
                    :hint="t('directInstanceHint')"
                    variant="form"
                  />
                </template>
                <a-select
                  v-bind="selectPopupProps"
                  :value="selectedInstanceValue"
                  :options="instanceOptions"
                  size="large"
                  style="width: 100%"
                  :placeholder="t('directPickInstance')"
                  :loading="nativeLoading"
                  :disabled="disabled"
                  @change="selectInstance"
                />
              </a-form-item>
            </a-col>
          </a-row>

          <a-alert type="info" show-icon :message="t('directBindAlert')" />

          <NativeAccountSection :panel="panel"
            :fields="native?.account ?? []"
            :values="nativeAccount"
            :loading="nativeLoading"
            :saving="nativeSaving"
            :selected="native?.instanceIdx ?? null"
            :disabled="disabled"
            @update:value="setNativeAccountValue"
            @save="saveNativeAccount"
          />
        </template>

        <UserGame :panel="panel" v-else :disabled="loading || disabled" />

        <a-row :gutter="24">
          <a-col :xs="24" :md="12">
            <a-form-item>
              <template #label>
                <FieldLabelWithHint :text="t('afterDone')" :hint="t('afterDoneHint')" variant="form" />
              </template>
              <a-select
                v-bind="selectPopupProps"
                :value="afterDoneValue"
                :options="afterDoneOptions"
                size="large"
                style="width: 100%"
                :loading="nativeLoading"
                :disabled="disabled"
                @change="saveAfterDone"
              />
            </a-form-item>
          </a-col>
        </a-row>
      </template>
    </BasicInfoBlock>

    <a-form v-if="hasRoot" layout="vertical" class="zzzod-panel">
      <SectionCard variant="plain" :title="t('launchArgsTitle')">
        <template #actions>
          <a-tooltip :title="t('launchArgsSwitchHint')">
            <QuestionCircleOutlined class="zzzod-help-icon" />
          </a-tooltip>
          <a-switch
            :checked="launchArgumentOn"
            :disabled="disabled || nativeLoading"
            @change="saveLaunchArgument"
          />
        </template>
        <p class="zzzod-section-desc">{{ t('launchArgsDesc') }}</p>
        <a-collapse :active-key="launchArgsOpen" :bordered="false" @change="selectLaunchArgsPanel">
          <a-collapse-panel key="launch-args" :header="t('launchArgsDetail')">
            <a-spin :spinning="nativeLoading">
              <template v-if="nativeMode">
                <LaunchArgumentFields :panel="panel"
                  v-if="launchArgs"
                  v-model:screen-size="launchArgs.screen_size"
                  v-model:full-screen="launchArgs.full_screen"
                  v-model:popup-window="launchArgs.popup_window"
                  v-model:dx12="launchArgs.dx12"
                  v-model:monitor="launchArgs.monitor"
                  v-model:advanced-arguments="launchArgs.launch_argument_advance"
                  :disabled="disabled || !launchArgs.launch_argument"
                  @save-screen-size="saveNativeLaunchField('screen_size', $event)"
                  @save-full-screen="saveNativeLaunchField('full_screen', $event)"
                  @save-popup-window="saveNativeLaunchField('popup_window', $event)"
                  @save-dx12="saveNativeLaunchField('dx12', $event)"
                  @save-monitor="saveNativeLaunchField('monitor', $event)"
                  @save-advanced-arguments="saveNativeLaunchField('launch_argument_advance', $event)"
                />
                <NoData v-else :description="t('directPickInstanceFirst')" />
              </template>
              <LaunchArgumentFields :panel="panel"
                v-else
                :screen-size="String(config.Game?.ScreenSize ?? '1920x1080')"
                :full-screen="String(config.Game?.FullScreen ?? '0')"
                :popup-window="Boolean(config.Game?.PopupWindow)"
                :dx12="Boolean(config.Game?.Dx12)"
                :monitor="String(config.Game?.Monitor ?? '1')"
                :advanced-arguments="String(config.Game?.LaunchArgumentAdvance ?? '')"
                :disabled="disabled || !launchArgumentOn"
                @save-screen-size="saveGameScreenSize"
                @save-full-screen="saveGameFullScreen"
                @save-popup-window="saveGamePopupWindow"
                @save-dx12="saveGameDx12"
                @save-monitor="saveGameMonitor"
                @save-advanced-arguments="saveGameAdvancedArguments"
              />
            </a-spin>
          </a-collapse-panel>
        </a-collapse>
      </SectionCard>

      <SectionCard variant="plain">
        <a-alert v-if="reloadHint" type="info" show-icon :message="t('importReload')" />
        <TaskBoard :panel="panel"
          v-if="taskList"
          :key="'tasks' + taskScope"
          :tasks="taskList"
          :description="taskDescription"
          :instance-idx="native?.instanceIdx"
          :disabled="loading || disabled"
          @save="saveTasks"
        />
        <a-alert v-else type="error" show-icon :message="t('appListInvalid')" />
        <a-alert v-if="savingTaskSettings" type="info" show-icon role="status" :message="t('taskConfigSaving')" />
        <TeamSettings
          :panel="panel"
          v-if="!nativeMode || native"
          :key="'teams' + taskScope"
          :instance-idx="nativeMode ? native?.instanceIdx : undefined"
          :disabled="loading || disabled"
        />
      </SectionCard>
    </a-form>

    <a-spin v-else-if="loading" />

    <ScriptHooksBlock :panel="panel" />
    <NotifyBlock :panel="panel" />
  </div>
</template>
