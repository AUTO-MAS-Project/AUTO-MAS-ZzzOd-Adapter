<script setup lang="ts">
import { computed, reactive, watch } from 'vue'
import { QuestionCircleOutlined } from '@ant-design/icons-vue'
import {
  FieldLabelWithHint,
  ScriptHardTimeoutField,
  ScriptRunLimitField,
  SectionCard,
} from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import type { Value } from '../../shared/types'
import { createOperationFeedback } from '../../shared/operationFeedback'

const props = defineProps<{ panel: PluginPanelContext }>()
const panel = usePanel(props.panel)
const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)
const feedback = createOperationFeedback(panel.notify)
const { working, error, run } = feedback
const disabled = computed(() => panel.locked.value || panel.busy.value || working.value)
const config = panel.values

const game = reactive({
  Enabled: false,
  LaunchBeforeTask: false,
  Arguments: '',
  WaitTime: 60,
  CloseOnFinish: true,
  AccountSwitch: '单实例切换',
})
const limits = reactive({
  HardTimeLimit: 120,
  ProxyTimesLimit: 0,
  RunTimesLimit: 3,
  RunTimeLimit: 40,
})

watch(
  [config, () => panel.configRevision.value],
  ([latest]) => {
    const gameFields = latest.Game ?? {}
    const runFields = latest.Run ?? {}
    game.Enabled = Boolean(gameFields.Enabled)
    game.LaunchBeforeTask = Boolean(gameFields.LaunchBeforeTask)
    game.Arguments = String(gameFields.Arguments ?? '')
    game.WaitTime = Number(gameFields.WaitTime ?? 60)
    game.CloseOnFinish = gameFields.CloseOnFinish !== false
    game.AccountSwitch = String(gameFields.AccountSwitch ?? '单实例切换')
    limits.HardTimeLimit = Number(runFields.HardTimeLimit ?? 120)
    limits.ProxyTimesLimit = Number(runFields.ProxyTimesLimit ?? 0)
    limits.RunTimesLimit = Number(runFields.RunTimesLimit ?? 3)
    limits.RunTimeLimit = Number(runFields.RunTimeLimit ?? 40)
  },
  { immediate: true, deep: true }
)

const accountSwitchOptions = computed(() => [
  { label: t('accountSwitchSingle'), value: '单实例切换' },
  { label: t('accountSwitchMulti'), value: '多实例切换' },
  { label: t('accountSwitchMas'), value: 'MAS切换', disabled: true },
])

const accountSwitchHint = computed(() => {
  const hints: Record<string, string> = {
    单实例切换: t('accountSwitchSingleHint'),
    多实例切换: t('accountSwitchMultiHint'),
    MAS切换: t('accountSwitchMasHint'),
  }
  return (
    hints[game.AccountSwitch] ??
    t('accountSwitch16x9ArgHint', { p0: '-screen-width 1920 -screen-height 1080' })
  )
})

function commitGame(field: string, value: Value) {
  void run(async () => {
    const result = await panel.saveConfig([{ group: 'Game', field: field, value: value }], 'commit')
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  })
}

function commitRun(field: string, value: Value) {
  void run(async () => {
    const result = await panel.saveConfig([{ group: 'Run', field: field, value: value }], 'commit')
    if (!result.ok) throw new Error(result.message || t('saveFailed'))
  })
}

function switchEnabled(value: unknown) {
  game.Enabled = Boolean(value)
  commitGame('Enabled', game.Enabled)
}

function switchLaunchBeforeTask(value: unknown) {
  game.LaunchBeforeTask = Boolean(value)
  commitGame('LaunchBeforeTask', game.LaunchBeforeTask)
}

function switchCloseOnFinish(value: unknown) {
  game.CloseOnFinish = Boolean(value)
  commitGame('CloseOnFinish', game.CloseOnFinish)
}

function commitArguments() {
  if (game.Arguments === String(config.value.Game?.Arguments ?? '')) return
  commitGame('Arguments', game.Arguments)
}

function commitWaitTime() {
  if (game.WaitTime === Number(config.value.Game?.WaitTime ?? 60)) return
  commitGame('WaitTime', game.WaitTime)
}

function commitAccountSwitch(value: unknown) {
  game.AccountSwitch = String(value)
  commitGame('AccountSwitch', game.AccountSwitch)
}

function openSlots() {
  panel.openPage('slot-manage')
}
</script>

<template>
  <a-form layout="vertical" class="zzzod-panel">
    <a-alert v-if="error" type="error" show-icon closable :message="error" @close="error = ''" />

    <SectionCard variant="plain" :title="t('gameConfiguration')">
      <a-row :gutter="24">
        <a-col :xs="24" :md="12">
          <a-form-item>
            <template #label>
              <FieldLabelWithHint
                :text="t('enableGameConfiguration')"
                :hint="t('enableGameConfigurationHint')"
                variant="form"
              />
            </template>
            <a-select
              :value="game.Enabled"
              size="large"
              style="width: 100%"
              :disabled="disabled"
              @change="switchEnabled"
            >
              <a-select-option :value="true">{{ t('yes') }}</a-select-option>
              <a-select-option :value="false">{{ t('no') }}</a-select-option>
            </a-select>
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item>
            <template #label>
              <FieldLabelWithHint
                :text="t('launchGameBeforeTask')"
                :hint="t('launchBeforeTaskHint')"
                variant="form"
              />
            </template>
            <a-select
              :value="game.LaunchBeforeTask"
              size="large"
              style="width: 100%"
              :disabled="disabled || !game.Enabled"
              @change="switchLaunchBeforeTask"
            >
              <a-select-option :value="true">{{ t('yes') }}</a-select-option>
              <a-select-option :value="false">{{ t('no') }}</a-select-option>
            </a-select>
          </a-form-item>
        </a-col>
      </a-row>

      <a-row :gutter="24">
        <a-col :xs="24" :md="12">
          <a-form-item>
            <template #label>
              <FieldLabelWithHint
                :text="t('gameArguments')"
                :hint="t('gameArgumentsHint')"
                variant="form"
              />
            </template>
            <a-input
              v-model:value="game.Arguments"
              size="large"
              :placeholder="t('gameArgumentsPlaceholder')"
              :disabled="disabled || !game.Enabled"
              @blur="commitArguments"
              @press-enter="commitArguments"
            />
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item>
            <template #label>
              <FieldLabelWithHint
                :text="t('startupWait')"
                :hint="t('startupWaitHint')"
                variant="form"
              />
            </template>
            <a-input-number
              v-model:value="game.WaitTime"
              :min="0"
              :max="9999"
              size="large"
              style="width: 100%"
              :disabled="disabled || !game.Enabled"
              @blur="commitWaitTime"
              @press-enter="commitWaitTime"
            />
          </a-form-item>
        </a-col>
      </a-row>

      <a-row :gutter="24">
        <a-col :xs="24" :md="12">
          <a-form-item>
            <template #label>
              <FieldLabelWithHint
                :text="t('closeGameOnFinish')"
                :hint="t('closeGameOnFinishHint')"
                variant="form"
              />
            </template>
            <a-select
              :value="game.CloseOnFinish"
              size="large"
              style="width: 100%"
              :disabled="disabled"
              @change="switchCloseOnFinish"
            >
              <a-select-option :value="true">{{ t('yes') }}</a-select-option>
              <a-select-option :value="false">{{ t('no') }}</a-select-option>
            </a-select>
          </a-form-item>
        </a-col>
        <a-col :xs="24" :md="12">
          <a-form-item>
            <template #label>
              <FieldLabelWithHint
                :text="t('accountSwitch')"
                :hint="t('accountSwitchHint')"
                variant="form"
              />
            </template>
            <a-select
              :value="game.AccountSwitch"
              :options="accountSwitchOptions"
              size="large"
              style="width: 100%"
              :disabled="disabled"
              @change="commitAccountSwitch"
            />
            <span class="zzzod-control-hint">{{ accountSwitchHint }}</span>
          </a-form-item>
        </a-col>
      </a-row>

      <p class="zzzod-section-desc">{{ t('sharedGamePathHint') }}</p>
    </SectionCard>

    <SectionCard variant="plain" :title="t('runConfiguration')">
      <ScriptHardTimeoutField
        v-model:value="limits.HardTimeLimit"
        @save="commitRun('HardTimeLimit', limits.HardTimeLimit)"
      />
      <a-row :gutter="24">
        <a-col :xs="24" :md="8">
          <ScriptRunLimitField
            v-model="limits.ProxyTimesLimit"
            kind="daily"
            :label="t('dailyLimit')"
            :hint="t('dailyLimitHint')"
            enhanced
            @save="commitRun('ProxyTimesLimit', limits.ProxyTimesLimit)"
          />
        </a-col>
        <a-col :xs="24" :md="8">
          <ScriptRunLimitField
            v-model="limits.RunTimesLimit"
            kind="retry"
            :label="t('retryLimit')"
            :hint="t('retryLimitHint')"
            enhanced
            @save="commitRun('RunTimesLimit', limits.RunTimesLimit)"
          />
        </a-col>
        <a-col :xs="24" :md="8">
          <ScriptRunLimitField
            v-model="limits.RunTimeLimit"
            kind="timeout"
            :label="t('runTimeout')"
            :hint="t('runTimeoutHint')"
            enhanced
            @save="commitRun('RunTimeLimit', limits.RunTimeLimit)"
          />
        </a-col>
      </a-row>
    </SectionCard>

    <SectionCard variant="plain" :title="t('slotsManage')">
      <div class="zzzod-board-heading">
        <p class="zzzod-section-desc">{{ t('slotsManageDesc') }}</p>
        <a-tooltip :title="t('slotsManageHint')">
          <QuestionCircleOutlined class="zzzod-help-icon" />
        </a-tooltip>
      </div>
      <a-button type="primary" ghost size="large" :disabled="disabled" @click="openSlots">
        {{ t('slotsManageOpen') }}
      </a-button>
    </SectionCard>
  </a-form>
</template>
