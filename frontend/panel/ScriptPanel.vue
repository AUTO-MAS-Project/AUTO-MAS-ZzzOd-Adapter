<script setup lang="ts">
import { ref, watch } from 'vue'
import { SectionCard, StatusChip } from '@auto-mas/ui'
import { providePanel, type HostPluginPanelContext, type Value } from './bridge'
import FieldInput from './FieldInput.vue'
import SlotManager from './SlotManager.vue'

const props = defineProps<{ panel: HostPluginPanelContext }>()
const { config, error, revision, t, report, get, context, run, save, pickExe, fieldError } =
  providePanel(props.panel)

const rootPath = ref('')
const launchers = ref<{ original_available: boolean; integrated_available: boolean }>()
const loadingContext = ref(true)
const limits = [
  { field: 'HardTimeLimit', label: 'hardTimeLimit', min: 1 },
  { field: 'ProxyTimesLimit', label: 'dailyLimit', min: 0 },
  { field: 'RunTimesLimit', label: 'retryLimit', min: 1 },
  { field: 'RunTimeLimit', label: 'runTimeout', min: 1 },
]

watch(
  revision,
  async (_, __, onCleanup) => {
    let current = true
    onCleanup(() => {
      current = false
    })
    loadingContext.value = true
    try {
      const status = await context<{ rootPath: string }>()
      if (!current) return
      rootPath.value = status.rootPath
      launchers.value = undefined
      if (status.rootPath) {
        const result = await get<NonNullable<typeof launchers.value>>('launchers')
        if (current) launchers.value = result
      }
    } catch (cause) {
      if (current) report(cause)
    } finally {
      if (current) loadingContext.value = false
    }
  },
  { immediate: true }
)

function saveGame(field: string, value: Value) {
  void run(() => save('Game', field, value))
}

function chooseGame() {
  void run(async () => {
    const path = await pickExe()
    if (path) await save('Game', 'Path', path)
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

    <SectionCard variant="plain" :title="t('gameConfiguration')">
      <a-row :gutter="24">
        <a-col :xs="24" :md="12">
          <FieldInput
            :label="t('accountSwitch')"
            :value="config.Game?.AccountSwitch ?? ''"
            :error="fieldError('Game', 'AccountSwitch')"
            :options="[
              { value: '单实例切换', label: t('accountSwitchSingle') },
              { value: '多实例切换', label: t('accountSwitchMulti') },
            ]"
            @change="saveGame('AccountSwitch', $event)"
          />
        </a-col>
        <a-col :xs="24" :md="12">
          <FieldInput
            :label="t('enableGameConfiguration')"
            :value="Boolean(config.Game?.Enabled)"
            @change="saveGame('Enabled', $event)"
          />
        </a-col>
        <template v-if="config.Game?.Enabled">
          <a-col :xs="24" :md="12">
            <FieldInput
              :label="t('gamePath')"
              :value="config.Game?.Path ?? null"
              :error="fieldError('Game', 'Path')"
              browse
              @change="saveGame('Path', $event || null)"
              @browse="chooseGame"
            />
          </a-col>
          <a-col :xs="24" :md="12">
            <FieldInput
              :label="t('gameArguments')"
              :value="config.Game?.Arguments ?? ''"
              :error="fieldError('Game', 'Arguments')"
              @change="saveGame('Arguments', $event)"
            />
          </a-col>
          <a-col :xs="24" :md="12">
            <FieldInput
              :label="t('startupWait')"
              :value="config.Game?.WaitTime ?? null"
              :error="fieldError('Game', 'WaitTime')"
              type="number"
              :min="0"
              :max="9999"
              @change="saveGame('WaitTime', $event)"
            />
          </a-col>
          <a-col :xs="24" :md="12">
            <FieldInput
              :label="t('launchGameBeforeTask')"
              :value="Boolean(config.Game?.LaunchBeforeTask)"
              @change="saveGame('LaunchBeforeTask', $event)"
            />
          </a-col>
          <a-col :xs="24" :md="12">
            <FieldInput
              :label="t('closeGameOnFinish')"
              :value="Boolean(config.Game?.CloseOnFinish)"
              @change="saveGame('CloseOnFinish', $event)"
            />
          </a-col>
        </template>
      </a-row>
    </SectionCard>

    <SectionCard variant="plain" :title="t('runConfiguration')">
      <a-row :gutter="24">
        <a-col v-for="limit in limits" :key="limit.field" :xs="24" :md="12">
          <FieldInput
            :label="t(limit.label)"
            :value="config.Run?.[limit.field] ?? null"
            :error="fieldError('Run', limit.field)"
            type="number"
            :min="limit.min"
            :max="9999"
            @change="run(() => save('Run', limit.field, $event))"
          />
        </a-col>
      </a-row>
    </SectionCard>

    <SectionCard variant="plain" :title="t('launcherMode')">
      <a-spin v-if="loadingContext && !rootPath" />
      <a-alert v-else-if="!rootPath" type="info" show-icon :message="t('rootPathRequired')" />
      <a-descriptions v-else-if="launchers" bordered size="small" :column="{ xs: 1, sm: 2 }">
        <a-descriptions-item :label="t('launcherOriginal')">
          <StatusChip
            :tone="launchers.original_available ? 'success' : 'neutral'"
            :label="t(launchers.original_available ? 'available' : 'unavailable')"
          />
        </a-descriptions-item>
        <a-descriptions-item :label="t('launcherIntegrated')">
          <StatusChip
            :tone="launchers.integrated_available ? 'success' : 'neutral'"
            :label="t(launchers.integrated_available ? 'available' : 'unavailable')"
          />
        </a-descriptions-item>
      </a-descriptions>
    </SectionCard>

    <SlotManager v-if="rootPath" :key="rootPath" />
  </a-form>
</template>
