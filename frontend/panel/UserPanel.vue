<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ImportOutlined } from '@ant-design/icons-vue'
import { SectionCard } from '@auto-mas/ui'
import { providePanel, type HostPluginPanelContext, type Value } from './bridge'
import type { Instance, NativeConfig, Task } from './types'
import FieldInput from './FieldInput.vue'
import InstanceManager from './InstanceManager.vue'
import TaskBoard from './TaskBoard.vue'
import TeamSettings from './TeamSettings.vue'
import UserGame from './UserGame.vue'

type Context = { rootPath: string; base: 'shared' | 'independent' | 'native' }
type App = Pick<Task, 'app_id' | 'enabled'>
type CatalogItem = Omit<Task, 'enabled'> & { default_group: boolean }

const props = defineProps<{ panel: HostPluginPanelContext }>()
const {
  config,
  revision,
  disabled,
  working,
  error,
  t,
  report,
  context,
  get,
  post,
  run,
  save,
  confirm,
  fieldError,
} = providePanel(props.panel)

const editor = ref<Context>()
const instances = ref<Instance[]>([])
const native = ref<NativeConfig>()
const catalog = ref<CatalogItem[]>([])
const importIdx = ref<string | undefined>(undefined)
const loading = ref(true)
const needsReload = ref(false)
const importRevision = ref(0)

const direct = computed(() => editor.value?.base === 'native')
const taskScope = computed(() =>
  JSON.stringify([
    editor.value?.rootPath,
    editor.value?.base,
    native.value?.instanceIdx,
    importRevision.value,
  ])
)
const taskList = computed(() => {
  if (direct.value) return native.value?.tasks ?? []
  let apps: App[]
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
      .map(item => ({ ...item, enabled: false })),
    ...apps.map(item => ({
      app_name: item.app_id,
      ...indexed.get(item.app_id),
      ...item,
      enabled: !!item.enabled,
    })),
  ]
})
const afterDoneOptions = computed(() => [
  { value: '无', label: t('afterDoneNone') },
  { value: '关闭游戏', label: t('afterDoneCloseGame') },
  { value: '关机', label: t('afterDoneShutdown') },
])
const instanceOptions = computed(() =>
  instances.value.map(item => ({
    label: `${item.idx} · ${item.name}`,
    value: String(item.idx),
  }))
)

function getNative(instanceIdx: number) {
  return get<NativeConfig>('native-config', { instanceIdx })
}

watch(
  revision,
  async (_, __, onCleanup) => {
    let current = true
    onCleanup(() => {
      current = false
    })
    loading.value = true
    try {
      const status = await context<Context>()
      if (!current) return
      editor.value = status
      if (status.rootPath) {
        const [instanceData, taskData] = await Promise.all([
          get<{ data: Instance[] }>('instances'),
          status.base === 'native' ? null : get<{ data: CatalogItem[] }>('catalog'),
        ])
        if (!current) return
        const items = instanceData.data
        const selected =
          items.find(item => item.idx === native.value?.instanceIdx) ??
          items.find(item => item.active) ??
          items[0]
        instances.value = items
        catalog.value = taskData?.data ?? []
        native.value = undefined
        const next =
          status.base === 'native' && selected ? await getNative(selected.idx) : undefined
        if (current) native.value = next
      } else {
        instances.value = []
        native.value = undefined
        catalog.value = []
      }
      if (current) needsReload.value = false
    } catch (cause) {
      if (current) report(cause)
    } finally {
      if (current) loading.value = false
    }
  },
  { immediate: true }
)

function selectInstance(value: Value) {
  void run(async () => {
    native.value = await getNative(Number(value))
  })
}

async function updateInstances(items: Instance[], added?: number) {
  // The parent operation already holds the panel write guard.
  instances.value = items
  const selected =
    added ??
    items.find(item => item.idx === native.value?.instanceIdx)?.idx ??
    items.find(item => item.active)?.idx ??
    items[0]?.idx
  if (selected !== native.value?.instanceIdx) {
    native.value = undefined
    if (selected !== undefined) native.value = await getNative(selected)
  }
}

async function persistNative(patch: object) {
  native.value = await post<NativeConfig>('native-config/save', {
    instanceIdx: native.value!.instanceIdx,
    ...patch,
  })
}

function saveNative(patch: object) {
  void run(() => persistNative(patch))
}

function saveTasks(tasks: Task[]) {
  const values = tasks.map(({ app_id, enabled }) => ({ app_id, enabled }))
  if (direct.value) saveNative({ tasks: values })
  else void run(() => save('OneDragon', 'AppList', JSON.stringify(values)))
}

function importConfig() {
  if (!importIdx.value) return
  void run(async () => {
    if (!(await confirm(t('importConfirmDesc'), true))) return
    const previousRevision = revision.value
    await post('import', { instanceIdx: Number(importIdx.value) })
    importRevision.value++
    needsReload.value = revision.value === previousRevision
  })
}
</script>

<template>
  <a-form layout="vertical" class="zzzod-panel">
    <a-alert
      v-if="error"
      type="error"
      show-icon
      closable
      :message="error"
      @close="error = ''"
    />

    <a-alert v-if="needsReload" type="success" show-icon :message="t('importReload')" />

    <a-spin v-else-if="loading && !editor" />

    <template v-else-if="editor">
      <a-alert
        v-if="!editor.rootPath"
        type="info"
        show-icon
        :message="t('rootPathRequired')"
      />

      <template v-else>
        <SectionCard v-if="direct" variant="plain" :title="t('directInstance')">
          <a-row v-if="instances.length" :gutter="24">
            <a-col :xs="24" :md="12">
              <FieldInput
                :label="t('directInstance')"
                :value="native ? String(native.instanceIdx) : ''"
                :options="instanceOptions"
                :disabled="loading"
                @change="selectInstance"
              />
            </a-col>
            <a-col v-if="native" :xs="24" :md="12">
              <FieldInput
                :label="t('directInstanceRun')"
                :value="native.instanceRun"
                :options="[
                  { value: '仅运行当前', label: t('instanceRunCurrent') },
                  { value: '全部实例', label: t('instanceRunAll') },
                ]"
                :disabled="loading"
                @change="saveNative({ instanceRun: $event })"
              />
            </a-col>
          </a-row>
          <a-alert
            v-else
            type="info"
            show-icon
            :message="t('directPickInstanceFirst')"
          />
          <InstanceManager
            :instances="instances"
            :update-instances="updateInstances"
            :disabled="loading"
          />
        </SectionCard>

        <SectionCard v-else-if="instances.length" variant="plain" :title="t('quickImport')">
          <div class="zzzod-import-row">
            <a-select
              v-model:value="importIdx"
              size="large"
              :options="instanceOptions"
              :placeholder="t('importPlaceholder')"
              :disabled="disabled || loading"
              allow-clear
            />
            <a-button
              type="primary"
              size="large"
              :disabled="disabled || loading || !importIdx"
              :loading="working"
              @click="importConfig"
            >
              <template #icon><ImportOutlined /></template>
              {{ t('import') }}
            </a-button>
          </div>
        </SectionCard>
      </template>

      <template v-if="!direct || native">
        <UserGame
          :native="native"
          :persist-native="persistNative"
          :disabled="loading"
          @save-native="saveNative"
        />

        <SectionCard variant="plain" :title="t('oneDragonConfig')">
          <a-row :gutter="24">
            <a-col :xs="24" :md="12">
              <FieldInput
                :label="t('afterDone')"
                :value="native?.afterDone ?? config.OneDragon?.AfterDone ?? ''"
                :error="direct ? undefined : fieldError('OneDragon', 'AfterDone')"
                :options="afterDoneOptions"
                :disabled="loading"
                @change="
                  direct
                    ? saveNative({ afterDone: $event })
                    : run(() => save('OneDragon', 'AfterDone', $event))
                "
              />
            </a-col>
          </a-row>

          <template v-if="editor.rootPath">
            <TaskBoard
              v-if="taskList"
              :key="'tasks' + taskScope"
              :tasks="taskList"
              :instance-idx="native?.instanceIdx"
              :disabled="loading"
              @save="saveTasks"
            />
            <a-alert v-else type="error" show-icon :message="t('appListInvalid')" />
            <TeamSettings :key="'teams' + taskScope" :instance-idx="native?.instanceIdx" />
          </template>
        </SectionCard>
      </template>
    </template>
  </a-form>
</template>
