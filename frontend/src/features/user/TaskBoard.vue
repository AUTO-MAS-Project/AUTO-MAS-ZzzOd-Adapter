<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import draggable from 'vuedraggable'
import {
  ExportOutlined,
  HistoryOutlined,
  QuestionCircleOutlined,
  SettingOutlined,
  SortAscendingOutlined,
} from '@ant-design/icons-vue'
import { NoData } from '@auto-mas/ui'
import { usePanel } from '../../shared/bridge'
import TaskSettings from './TaskSettings.vue'
import type { Task } from '../../shared/types'

const props = defineProps<{ tasks: Task[]; instanceIdx?: number; disabled?: boolean }>()
const emit = defineEmits<{ save: [tasks: Task[]] }>()
const { disabled: panelDisabled, t, openRestoreModal, startNativeSession } = usePanel()

const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))
const editing = ref<Task>()
const draft = ref<Task[]>([])

watch(
  () => props.tasks,
  tasks => {
    draft.value = tasks.map(task => ({ ...task }))
  },
  { immediate: true, deep: true }
)

const enabledCount = computed(() => draft.value.filter(task => task.enabled).length)

const draggableTasks = computed({
  get: () => draft.value,
  set: (next: Task[]) => {
    if (isDisabled.value) return
    draft.value = next
    emit('save', next)
  },
})

function commit(next: Task[]) {
  draft.value = next
  emit('save', next)
}

function toggle(task: Task) {
  if (isDisabled.value) return
  commit(
    draft.value.map(item =>
      item.app_id === task.app_id ? { ...item, enabled: !item.enabled } : item
    )
  )
}

function sortEnabledFirst() {
  if (isDisabled.value) return
  commit([...draft.value].sort((left, right) => Number(right.enabled) - Number(left.enabled)))
}

function openSettings(task: Task) {
  editing.value = task
}

function openRestore() {
  openRestoreModal()
}

function configureNative() {
  void startNativeSession()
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
        <a-button size="small" :disabled="isDisabled || !draft.length" @click="sortEnabledFirst">
          <template #icon><SortAscendingOutlined /></template>
          {{ t('sortTasks') }}
        </a-button>
        <a-button size="small" :disabled="isDisabled" @click="openRestore">
          <template #icon><HistoryOutlined /></template>
          {{ t('configRestore') }}
        </a-button>
      </div>
    </div>

    <p class="zzzod-section-desc">{{ t('oneDragonDesc') }}</p>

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
    >
      <template #item="{ element: task }">
        <div class="zzzod-cap-card" :class="{ 'is-off': !task.enabled }">
          <span class="zzzod-cap-drag" :title="t('dragSortHint')" :aria-label="t('dragSortHint')">
            <span class="zzzod-cap-dots" aria-hidden="true"></span>
          </span>
          <span class="zzzod-cap-name" :title="task.app_name">{{ task.app_name }}</span>
          <div v-if="task.enabled" class="zzzod-cap-actions">
            <a-tooltip v-if="task.configurable" :title="t('taskSettings')">
              <a-button
                size="small"
                type="text"
                class="zzzod-cap-gear"
                :disabled="isDisabled"
                :aria-label="t('taskSettings')"
                @click="openSettings(task)"
              >
                <template #icon><SettingOutlined /></template>
              </a-button>
            </a-tooltip>
            <a-tooltip v-if="task.jump" :title="t('taskNativeHint')">
              <a-button
                size="small"
                type="text"
                class="zzzod-cap-gear"
                :disabled="isDisabled"
                :aria-label="t('taskNative')"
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

    <TaskSettings
      v-if="editing"
      :key="editing.app_id"
      :task="editing"
      :instance-idx="instanceIdx"
      @close="editing = undefined"
    />
  </div>
</template>
