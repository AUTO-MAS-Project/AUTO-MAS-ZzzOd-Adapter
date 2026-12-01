<script setup lang="ts">
import { computed, ref } from 'vue'
import draggable from 'vuedraggable'
import {
  ArrowDownOutlined,
  ArrowUpOutlined,
  HolderOutlined,
  SettingOutlined,
  SortAscendingOutlined,
} from '@ant-design/icons-vue'
import { NoData } from '@auto-mas/ui'
import { usePanel } from './bridge'
import TaskSettings from './TaskSettings.vue'
import type { Task } from './types'

const props = defineProps<{ tasks: Task[]; instanceIdx?: number; disabled?: boolean }>()
const emit = defineEmits<{ save: [tasks: Task[]] }>()
const { disabled: panelDisabled, t } = usePanel()
const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))
const editing = ref<Task>()

const draggableTasks = computed({
  get: () => props.tasks,
  set: (next: Task[]) => {
    if (!isDisabled.value) emit('save', next)
  },
})

function move(from: number, to: number) {
  if (isDisabled.value || from === to) return
  const list = [...props.tasks]
  list.splice(to, 0, list.splice(from, 1)[0])
  emit('save', list)
}

function toggle(task: Task, enabled: boolean) {
  if (isDisabled.value) return
  emit(
    'save',
    props.tasks.map(item => (item === task ? { ...item, enabled } : item))
  )
}

function sort() {
  emit(
    'save',
    [...props.tasks].sort((left, right) => Number(right.enabled) - Number(left.enabled))
  )
}
</script>

<template>
  <div class="zzzod-actions">
    <span class="zzzod-section-subtitle">{{ t('oneDragonConfig') }}</span>
    <a-button size="small" :disabled="isDisabled || !tasks.length" @click="sort">
      <template #icon><SortAscendingOutlined /></template>
      {{ t('sortTasks') }}
    </a-button>
  </div>

  <NoData v-if="!tasks.length" :description="t('noTasks')" />

  <draggable
    v-else
    v-model="draggableTasks"
    item-key="app_id"
    :animation="200"
    handle=".zzzod-drag-handle"
    :disabled="isDisabled"
    class="zzzod-task-list"
  >
    <template #item="{ element: task, index }">
      <div class="zzzod-task-row" :class="{ 'zzzod-task-row--disabled': !task.enabled }">
        <span class="zzzod-drag-handle" aria-hidden="true">
          <HolderOutlined />
        </span>
        <a-switch
          size="small"
          :checked="task.enabled"
          :disabled="isDisabled"
          @change="(checked: boolean | string | number) => toggle(task, Boolean(checked))"
        />
        <span class="zzzod-task-name">{{ task.app_name }}</span>
        <a-space size="small" class="zzzod-task-actions">
          <a-button
            size="small"
            type="text"
            :disabled="isDisabled || index === 0"
            :aria-label="t('moveUp') + ' ' + task.app_name"
            @click="move(index, index - 1)"
          >
            <template #icon><ArrowUpOutlined /></template>
          </a-button>
          <a-button
            size="small"
            type="text"
            :disabled="isDisabled || index === tasks.length - 1"
            :aria-label="t('moveDown') + ' ' + task.app_name"
            @click="move(index, index + 1)"
          >
            <template #icon><ArrowDownOutlined /></template>
          </a-button>
          <a-button
            v-if="task.configurable"
            size="small"
            :disabled="isDisabled"
            @click="editing = task"
          >
            <template #icon><SettingOutlined /></template>
            {{ t('taskSettings') }}
          </a-button>
          <a-tag v-else-if="task.jump" color="default">{{ t('taskNative') }}</a-tag>
        </a-space>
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
</template>
