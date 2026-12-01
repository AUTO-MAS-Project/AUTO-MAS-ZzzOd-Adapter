<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { FolderOpenOutlined } from '@ant-design/icons-vue'
import { SwitchTile } from '@auto-mas/ui'
import { usePanel, type Option, type Value } from './bridge'

const props = defineProps<{
  label: string
  value: Value
  options?: Option[]
  type?: 'text' | 'number' | 'password'
  min?: number
  max?: number
  browse?: boolean
  disabled?: boolean
  error?: string
  placeholder?: string
}>()
const emit = defineEmits<{ change: [value: Value]; browse: [] }>()

const { disabled: panelDisabled, t } = usePanel()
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

const selectOptions = computed(() => {
  if (!props.options) return []
  const current = String(props.value ?? '')
  if (current && !props.options.some(option => option.value === current)) {
    return [{ value: current, label: current }, ...props.options]
  }
  return props.options
})

const selectValue = computed(() => {
  const current = String(props.value ?? '')
  if (current === '' && !props.options?.some(option => option.value === '')) return undefined
  return current
})

function emitChange(next: Value) {
  if (next !== props.value) emit('change', next)
}

function commitText() {
  emitChange(textDraft.value)
}

function handleTextChange(event: Event) {
  if (event.type === 'click') commitText()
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
      :title="label"
      :checked="value"
      :disabled="isDisabled"
      @change="(checked: boolean) => emitChange(checked)"
    />
  </div>

  <a-form-item v-else :validate-status="error ? 'error' : undefined" :help="error">
    <template #label>
      <span class="zzzod-form-label">{{ label }}</span>
    </template>

    <a-select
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

    <a-input-group v-else-if="browse" compact class="zzzod-path-group">
      <a-input
        v-model:value="textDraft"
        size="large"
        :placeholder="placeholder"
        :disabled="isDisabled"
        allow-clear
        @change="handleTextChange"
        @blur="commitText"
        @press-enter="commitText"
      />
      <a-button
        size="large"
        class="zzzod-path-btn"
        :disabled="isDisabled"
        @click="emit('browse')"
      >
        <template #icon><FolderOpenOutlined /></template>
        {{ t('browse') }}
      </a-button>
    </a-input-group>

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
      @change="handleTextChange"
      @blur="commitText"
      @press-enter="commitText"
    />
  </a-form-item>
</template>
