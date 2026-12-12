<script setup lang="ts">
import { selectPopupProps } from '../../shared/selectProps'
import { computed } from 'vue'
import { FieldLabelWithHint } from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'

const props = defineProps<{ panel: PluginPanelContext; disabled?: boolean }>()
const screenSize = defineModel<string>('screenSize', { required: true })
const fullScreen = defineModel<string>('fullScreen', { required: true })
const popupWindow = defineModel<boolean>('popupWindow', { required: true })
const dx12 = defineModel<boolean>('dx12', { required: true })
const monitor = defineModel<string>('monitor', { required: true })
const advancedArguments = defineModel<string>('advancedArguments', { required: true })

const emit = defineEmits<{
  'save-screen-size': [value: string]
  'save-full-screen': [value: string]
  'save-popup-window': [value: boolean]
  'save-dx12': [value: boolean]
  'save-monitor': [value: string]
  'save-advanced-arguments': [value: string]
}>()
const panel = usePanel(props.panel)
const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)

const screenSizeOptions = [
  { label: '1920x1080', value: '1920x1080' },
  { label: '2560x1440', value: '2560x1440' },
  { label: '3840x2160', value: '3840x2160' },
]
const fullScreenOptions = computed(() => [
  { label: t('fullScreenWindowed'), value: '0' },
  { label: t('fullScreenFullscreen'), value: '1' },
])
const monitorOptions = [
  { label: '1', value: '1' },
  { label: '2', value: '2' },
  { label: '3', value: '3' },
  { label: '4', value: '4' },
]
</script>

<template>
  <a-row :gutter="24">
    <a-col :xs="24" :md="12">
      <a-form-item>
        <template #label>
          <FieldLabelWithHint :text="t('screenSize')" variant="form" />
        </template>
        <a-select
          v-bind="selectPopupProps"
          v-model:value="screenSize"
          :options="screenSizeOptions"
          size="large"
          :disabled="disabled"
          style="width: 100%"
          @change="emit('save-screen-size', String($event))"
        />
      </a-form-item>
    </a-col>
    <a-col :xs="24" :md="12">
      <a-form-item>
        <template #label>
          <FieldLabelWithHint :text="t('fullScreen')" variant="form" />
        </template>
        <a-select
          v-bind="selectPopupProps"
          v-model:value="fullScreen"
          :options="fullScreenOptions"
          size="large"
          :disabled="disabled"
          style="width: 100%"
          @change="emit('save-full-screen', String($event))"
        />
      </a-form-item>
    </a-col>
  </a-row>

  <a-row :gutter="24">
    <a-col :xs="24" :md="12">
      <a-form-item>
        <template #label>
          <FieldLabelWithHint :text="t('popupWindow')" variant="form" />
        </template>
        <a-switch
          v-model:checked="popupWindow"
          :disabled="disabled"
          @change="emit('save-popup-window', Boolean($event))"
        />
      </a-form-item>
    </a-col>
    <a-col :xs="24" :md="12">
      <a-form-item>
        <template #label>
          <FieldLabelWithHint :text="t('dx12')" :hint="t('dx12Hint')" variant="form" />
        </template>
        <a-switch
          v-model:checked="dx12"
          :disabled="disabled"
          @change="emit('save-dx12', Boolean($event))"
        />
      </a-form-item>
    </a-col>
  </a-row>

  <a-row :gutter="24">
    <a-col :xs="24" :md="12">
      <a-form-item>
        <template #label>
          <FieldLabelWithHint :text="t('monitor')" variant="form" />
        </template>
        <a-select
          v-bind="selectPopupProps"
          v-model:value="monitor"
          :options="monitorOptions"
          size="large"
          :disabled="disabled"
          style="width: 100%"
          @change="emit('save-monitor', String($event))"
        />
      </a-form-item>
    </a-col>
  </a-row>

  <a-row :gutter="24">
    <a-col :span="24">
      <a-form-item>
        <template #label>
          <FieldLabelWithHint :text="t('advanceArgs')" variant="form" />
        </template>
        <a-input
          v-model:value="advancedArguments"
          :placeholder="t('advanceArgsPlaceholder')"
          size="large"
          :disabled="disabled"
          @blur="emit('save-advanced-arguments', advancedArguments)"
        />
      </a-form-item>
    </a-col>
  </a-row>
</template>
