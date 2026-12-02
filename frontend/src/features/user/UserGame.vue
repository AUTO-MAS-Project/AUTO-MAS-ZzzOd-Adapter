<script setup lang="ts">
import { computed } from 'vue'
import { SectionCard } from '@auto-mas/ui'
import { usePanel, type Value } from '../../shared/bridge'
import FieldInput from './FieldInput.vue'

const props = defineProps<{ disabled?: boolean }>()
const { config, t, run, save, fieldError } = usePanel()

const regions = computed(() =>
  ['cn', 'cn_b', 'us', 'eu', 'asia', 'twhkmo'].map(value => ({
    value,
    label: t('region.' + value),
  }))
)
const languages = computed(() =>
  ['cn', 'en'].map(value => ({ value, label: t('language.' + value) }))
)
const isBilibili = computed(() => String(config.value.Game?.GameRegion ?? '') === 'cn_b')

function persist(field: string, value: Value) {
  void run(() => save('Game', field, value))
}
</script>

<template>
  <SectionCard variant="plain" :title="t('gameConfiguration')">
    <a-row :gutter="24">
      <a-col :xs="24" :md="12">
        <FieldInput
          :label="t('gameRegion')"
          :value="config.Game?.GameRegion ?? ''"
          :error="fieldError('Game', 'GameRegion')"
          :options="regions"
          :disabled="props.disabled"
          @change="persist('GameRegion', $event)"
        />
      </a-col>
      <a-col :xs="24" :md="12">
        <FieldInput
          :label="t('gameLanguage')"
          :value="config.Game?.GameLanguage ?? ''"
          :error="fieldError('Game', 'GameLanguage')"
          :options="languages"
          :disabled="props.disabled"
          @change="persist('GameLanguage', $event)"
        />
      </a-col>
      <a-col v-if="isBilibili" :xs="24" :md="12">
        <FieldInput
          :label="t('bilibiliAccount')"
          :value="config.Game?.BilibiliAccountName ?? ''"
          :error="fieldError('Game', 'BilibiliAccountName')"
          :disabled="props.disabled"
          @change="persist('BilibiliAccountName', $event)"
        />
      </a-col>
    </a-row>
  </SectionCard>
</template>
