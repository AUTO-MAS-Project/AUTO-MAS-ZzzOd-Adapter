<script setup lang="ts">
import { selectPopupProps } from '../../shared/selectProps'
import { inject, computed, ref, watch } from 'vue'
import { SwitchTile } from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import type { Value, Option } from '../../shared/types'
import { operationFeedbackKey } from '../../shared/operationFeedback'

const props = defineProps<{ panel: PluginPanelContext
  label?: string
  value: Value
  options?: Option[]
  type?: 'text' | 'number' | 'password'
  min?: number
  max?: number
  disabled?: boolean
  error?: string
  placeholder?: string
  hint?: string
}>()
const emit = defineEmits<{ change: [value: Value] }>()

const panel = usePanel(props.panel)
const feedback = inject(operationFeedbackKey)
if (!feedback) throw new Error('Missing ZZZ-OD operation feedback')
const { working } = feedback
const panelDisabled = computed(() => panel.locked.value || panel.busy.value || working.value)
const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))

const textDraft = ref(String(props.value ?? ''))
const numberDraft = ref<number | null>(typeof props.value === 'number' ? props.value : null)

watch(
  () => props.value,
  next => {
    textDraft.value = String(next ?? '')
    numberDraft.value = typeof next === 'number' ? next : null
  }
)

const selectValue = computed(() => {
  const current = String(props.value ?? '')
  if (current === '' && !props.options?.some(option => option.value === '')) return undefined
  return current
})

const selectOptions = computed(() => {
  if (!props.options) return []
  const current = String(props.value ?? '')
  if (current && !props.options.some(option => option.value === current)) {
    return [{ value: current, label: current }, ...props.options]
  }
  return props.options
})

function emitChange(next: Value) {
  if (next !== props.value) emit('change', next)
}

function commitText() {
  emitChange(textDraft.value)
}

function commitNumber() {
  if (
    numberDraft.value === null ||
    Number.isNaN(numberDraft.value) ||
    (props.min !== undefined && numberDraft.value < props.min) ||
    (props.max !== undefined && numberDraft.value > props.max)
  ) {
    numberDraft.value = typeof props.value === 'number' ? props.value : null
    return
  }
  emitChange(numberDraft.value)
}
</script>

<template>
  <div v-if="typeof value === 'boolean'" class="zzzod-switch-item">
    <SwitchTile
      :title="label ?? ''"
      :checked="value"
      :disabled="isDisabled"
      @update:checked="emitChange"
    />
    <span v-if="hint" class="zzzod-control-hint">{{ hint }}</span>
  </div>

  <a-form-item v-else :validate-status="error ? 'error' : undefined" :help="error">
    <template v-if="label" #label>
      <span class="zzzod-form-label">{{ label }}</span>
    </template>

    <a-select
      v-bind="selectPopupProps"
      v-if="options"
      size="large"
      :value="selectValue"
      :options="selectOptions"
      :placeholder="placeholder"
      :show-search="selectOptions.length > 8"
      option-filter-prop="label"
      :disabled="isDisabled"
      style="width: 100%"
      @change="(val: unknown) => emitChange(val === undefined ? '' : String(val))"
    />

    <a-input-number
      v-else-if="type === 'number'"
      v-model:value="numberDraft"
      size="large"
      :min="min"
      :max="max"
      :disabled="isDisabled"
      style="width: 100%"
      @blur="commitNumber"
      @press-enter="commitNumber"
    />

    <a-input-password
      v-else-if="type === 'password'"
      v-model:value="textDraft"
      size="large"
      :placeholder="placeholder"
      :disabled="isDisabled"
      @blur="commitText"
      @press-enter="commitText"
    />

    <a-input
      v-else
      v-model:value="textDraft"
      size="large"
      :placeholder="placeholder"
      :disabled="isDisabled"
      allow-clear
      @blur="commitText"
      @press-enter="commitText"
    />

    <span v-if="hint" class="zzzod-control-hint">{{ hint }}</span>
  </a-form-item>
</template>
