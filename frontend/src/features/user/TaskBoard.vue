<script setup lang="ts">
import { inject, computed, onUnmounted, ref, watch } from 'vue'
import draggable from 'vuedraggable'
import {
  ExportOutlined,
  HistoryOutlined,
  QuestionCircleOutlined,
  SortAscendingOutlined,
} from '@ant-design/icons-vue'
import { NoData } from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import { operationFeedbackKey } from '../../shared/operationFeedback'
import TaskSettings from './TaskSettings.vue'
import type { Task } from '../../shared/types'

const props = defineProps<{
  panel: PluginPanelContext
  tasks: Task[]
  description: string
  instanceIdx?: number
  disabled?: boolean
  syncToken?: number
}>()
const emit = defineEmits<{
  toggle: [payload: { app_id: string; enabled: boolean }]
  reorder: [payload: { tasks: Task[]; expectedOrder: string[] }]
  dragging: [active: boolean]
}>()
const panel = usePanel(props.panel)
const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)
const feedback = inject(operationFeedbackKey)
if (!feedback) throw new Error('Missing ZZZ-OD operation feedback')
const { working } = feedback
const panelDisabled = computed(() => panel.locked.value || panel.busy.value || working.value)

const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))
const editing = ref<string>()
const draft = ref<Task[]>([])
const dragging = ref(false)
let reorderedDuringDrag = false
let syncMissedDuringDrag = false
let dragStartOrder: string[] | null = null

function syncDraft(tasks: Task[]) {
  draft.value = tasks.map(task => ({ ...task }))
}

watch(
  [() => props.tasks, () => props.syncToken],
  ([tasks]) => {
    if (dragging.value) {
      syncMissedDuringDrag = true
      return
    }
    syncDraft(tasks)
  },
  { immediate: true, deep: true }
)

const enabledCount = computed(() => draft.value.filter(task => task.enabled).length)

const draggableTasks = computed({
  get: () => draft.value,
  set: (next: Task[]) => {
    if (isDisabled.value) return
    const expectedOrder = dragStartOrder ?? draft.value.map(item => item.app_id)
    reorderedDuringDrag = true
    draft.value = next
    emit('reorder', { tasks: next, expectedOrder })
  },
})

function onDragStart() {
  reorderedDuringDrag = false
  syncMissedDuringDrag = false
  dragStartOrder = draft.value.map(item => item.app_id)
  dragging.value = true
  emit('dragging', true)
}

function onDragEnd() {
  dragging.value = false
  emit('dragging', false)
  if (!reorderedDuringDrag || syncMissedDuringDrag) {
    syncDraft(props.tasks)
  }
  reorderedDuringDrag = false
  syncMissedDuringDrag = false
  dragStartOrder = null
}

onUnmounted(() => {
  if (dragging.value) {
    dragging.value = false
    dragStartOrder = null
    emit('dragging', false)
  }
})

function toggle(task: Task) {
  if (isDisabled.value) return
  const nextEnabled = !task.enabled
  draft.value = draft.value.map(item =>
    item.app_id === task.app_id ? { ...item, enabled: nextEnabled } : item
  )
  emit('toggle', { app_id: task.app_id, enabled: nextEnabled })
}

function sortEnabledFirst() {
  if (isDisabled.value) return
  const expectedOrder = draft.value.map(item => item.app_id)
  const next = [...draft.value].sort((left, right) => Number(right.enabled) - Number(left.enabled))
  draft.value = next
  emit('reorder', { tasks: next, expectedOrder })
}

function openRestore() {
  panel.openRestoreModal?.()
}

function configureNative() {
  void panel.startNativeSession?.()
}
</script>

<template>
  <div class="zzzod-task-board">
    <div class="zzzod-board-header">
      <div class="zzzod-board-heading">
        <h3 class="zzzod-board-title">{{ t('oneDragonConfig') }}</h3>
        <a-tooltip :title="t('oneDragonConfigHint')">
          <QuestionCircleOutlined class="zzzod-help-icon" />
        </a-tooltip>
        <a-tag color="default">{{ t('taskEnabledSummary', { count: enabledCount }) }}</a-tag>
      </div>
      <div class="zzzod-board-actions">
        <a-tooltip :title="t('sortTasksHint')">
          <a-button size="small" :disabled="isDisabled || !draft.length" @click="sortEnabledFirst">
            <template #icon><SortAscendingOutlined /></template>
            {{ t('sortTasks') }}
          </a-button>
        </a-tooltip>
        <a-button size="small" :disabled="isDisabled" @click="openRestore">
          <template #icon><HistoryOutlined /></template>
          {{ t('configRestore') }}
        </a-button>
      </div>
    </div>

    <p class="zzzod-section-desc">{{ description }}</p>

    <NoData v-if="!draft.length" :description="t('noTasks')" />

    <draggable
      v-else
      v-model="draggableTasks"
      item-key="app_id"
      :animation="200"
      ghost-class="zzzod-cap-ghost"
      chosen-class="zzzod-cap-chosen"
      drag-class="zzzod-cap-dragging"
      handle=".zzzod-cap-drag"
      :disabled="isDisabled"
      class="zzzod-cap-grid"
      @start="onDragStart"
      @end="onDragEnd"
    >
      <template #item="{ element: task }">
        <div class="zzzod-cap-card" :class="{ 'is-off': !task.enabled }">
          <span class="zzzod-cap-drag" :title="t('dragSortHint')" :aria-label="t('dragSortHint')">
            <span class="zzzod-cap-dots" aria-hidden="true"></span>
          </span>
          <span class="zzzod-cap-name" :title="task.app_name">{{ task.app_name }}</span>
          <div v-if="task.enabled" class="zzzod-cap-actions">
            <TaskSettings
              :panel="panel"
              v-if="task.configurable"
              :task="task"
              :instance-idx="instanceIdx"
              :disabled="isDisabled"
              :open="editing === task.app_id"
              @update:open="open => {
                if (open) editing = task.app_id
                else if (editing === task.app_id) editing = undefined
              }"
            />
            <a-tooltip v-if="task.jump" :title="t('taskNativeHint')">
              <a-button
                size="small"
                type="text"
                class="zzzod-cap-gear"
                :disabled="isDisabled"
                :aria-label="t('taskNativeHint')"
                @click="configureNative"
              >
                <template #icon><ExportOutlined /></template>
              </a-button>
            </a-tooltip>
          </div>
          <button
            type="button"
            class="zzzod-cap-switch"
            :class="{ 'is-on': task.enabled }"
            :aria-pressed="task.enabled"
            :aria-label="task.app_name"
            :disabled="isDisabled"
            @click="toggle(task)"
          >
            <span class="zzzod-cap-dot"></span>
          </button>
        </div>
      </template>
    </draggable>
  </div>
</template>
