<script setup lang="ts">
import { computed } from 'vue'
import { SectionCard } from '@auto-mas/ui'
import { usePanel, type Value } from './bridge'
import FieldInput from './FieldInput.vue'
import type { NativeConfig } from './types'

const props = defineProps<{
  native?: NativeConfig
  persistNative: (patch: object) => Promise<void>
  disabled?: boolean
}>()
const emit = defineEmits<{ saveNative: [patch: object] }>()
const { config, t, run, save, pickExe, fieldError } = usePanel()

const regions = computed(() =>
  ['cn', 'cn_b', 'us', 'eu', 'asia', 'twhkmo'].map(value => ({
    value,
    label: t('region.' + value),
  }))
)
const languages = computed(() =>
  ['cn', 'en'].map(value => ({ value, label: t('language.' + value) }))
)
const nativeLabels: Record<string, string> = {
  game_region: 'gameRegion',
  game_path: 'gamePath',
  account: 'account',
  password: 'password',
  bilibili_account_name: 'bilibiliAccount',
  game_language: 'gameLanguage',
}

const launchFields = computed(() => [
  { field: 'LaunchArgument', native: 'launch_argument', label: t('launchArgsTitle'), bool: true },
  {
    field: 'ScreenSize',
    native: 'screen_size',
    label: t('screenSize'),
    options: ['1920x1080', '2560x1440', '3840x2160'].map(value => ({ value, label: value })),
  },
  {
    field: 'FullScreen',
    native: 'full_screen',
    label: t('fullScreen'),
    options: [
      { value: '0', label: t('fullScreenWindowed') },
      { value: '1', label: t('fullScreenFullscreen') },
    ],
  },
  { field: 'PopupWindow', native: 'popup_window', label: t('popupWindow'), bool: true },
  { field: 'Dx12', native: 'dx12', label: t('dx12'), bool: true },
  {
    field: 'Monitor',
    native: 'monitor',
    label: t('monitor'),
    options: ['1', '2', '3', '4'].map(value => ({ value, label: value })),
  },
  { field: 'LaunchArgumentAdvance', native: 'launch_argument_advance', label: t('advanceArgs') },
])
const launchEnabled = computed(() =>
  Boolean(props.native?.launchArgs.launch_argument ?? config.value.Game?.LaunchArgument)
)

function launchValue(field: string, nativeField: string, bool?: boolean): Value {
  const raw = props.native ? props.native.launchArgs[nativeField] : config.value.Game?.[field]
  return bool ? Boolean(raw) : (raw ?? '')
}

function saveManaged(field: string, value: Value) {
  void run(() => save('Game', field, value))
}

function saveAccount(field: string, value: Value) {
  emit('saveNative', { account: { [field]: value } })
}

function saveLaunch(field: string, nativeField: string, value: Value) {
  if (props.native)
    emit('saveNative', { launchArgs: { ...props.native.launchArgs, [nativeField]: value } })
  else saveManaged(field, value)
}

function chooseGame() {
  void run(async () => {
    const path = await pickExe()
    if (!path) return
    if (props.native) await props.persistNative({ account: { game_path: path } })
    else await save('Game', 'GamePath', path)
  })
}
</script>

<template>
  <SectionCard variant="plain" :title="t('gameConfiguration')">
    <a-row v-if="native" :gutter="24">
      <a-col v-for="field in native.account" :key="field.key" :xs="24" :md="12">
        <FieldInput
          :label="t(nativeLabels[field.key] ?? field.title)"
          :value="field.value"
          :type="field.key === 'password' ? 'password' : 'text'"
          :browse="field.key === 'game_path'"
          :disabled="disabled"
          :options="
            field.key === 'game_region'
              ? regions
              : field.key === 'game_language'
                ? languages
                : field.options.length
                  ? field.options
                  : undefined
          "
          @change="saveAccount(field.key, $event)"
          @browse="chooseGame"
        />
      </a-col>
    </a-row>

    <a-row v-else :gutter="24">
      <a-col :xs="24" :md="12">
        <FieldInput
          :label="t('gameRegion')"
          :value="config.Game?.GameRegion ?? ''"
          :error="fieldError('Game', 'GameRegion')"
          :options="regions"
          :disabled="disabled"
          @change="saveManaged('GameRegion', $event)"
        />
      </a-col>
      <a-col :xs="24" :md="12">
        <FieldInput
          :label="t('gameLanguage')"
          :value="config.Game?.GameLanguage ?? ''"
          :error="fieldError('Game', 'GameLanguage')"
          :options="languages"
          :disabled="disabled"
          @change="saveManaged('GameLanguage', $event)"
        />
      </a-col>
      <a-col :xs="24" :md="12">
        <FieldInput
          :label="t('gamePath')"
          :value="config.Game?.GamePath ?? null"
          :error="fieldError('Game', 'GamePath')"
          browse
          :disabled="disabled"
          @change="saveManaged('GamePath', $event || null)"
          @browse="chooseGame"
        />
      </a-col>
      <a-col v-if="config.Game?.GameRegion === 'cn_b'" :xs="24" :md="12">
        <FieldInput
          :label="t('bilibiliAccount')"
          :value="config.Game?.BilibiliAccountName ?? ''"
          :error="fieldError('Game', 'BilibiliAccountName')"
          :disabled="disabled"
          @change="saveManaged('BilibiliAccountName', $event)"
        />
      </a-col>
    </a-row>

    <a-row :gutter="24">
      <template v-for="field in launchFields" :key="field.field">
        <a-col
          v-if="field.field === 'LaunchArgument' || launchEnabled"
          :xs="24"
          :md="field.field === 'LaunchArgument' ? 24 : 12"
        >
          <FieldInput
            :label="field.label"
            :value="launchValue(field.field, field.native, field.bool)"
            :error="native ? undefined : fieldError('Game', field.field)"
            :options="field.options"
            :disabled="disabled"
            @change="saveLaunch(field.field, field.native, $event)"
          />
        </a-col>
      </template>
    </a-row>
  </SectionCard>
</template>
