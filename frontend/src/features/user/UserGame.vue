<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { FieldLabelWithHint } from '@auto-mas/ui'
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

const accountDraft = ref(String(config.value.Info?.Id ?? ''))
const passwordDraft = ref(String(config.value.Info?.Password ?? ''))

watch(
  () => [config.value.Info?.Id ?? '', config.value.Info?.Password ?? ''],
  ([nextAccount, nextPassword]) => {
    accountDraft.value = String(nextAccount)
    passwordDraft.value = String(nextPassword)
  }
)

function persist(field: string, value: Value) {
  void run(() => save('Game', field, value))
}

function commitAccount() {
  if (accountDraft.value === String(config.value.Info?.Id ?? '')) return
  const value = accountDraft.value
  void run(() => save('Info', 'Id', value))
}

function commitPassword() {
  if (passwordDraft.value === String(config.value.Info?.Password ?? '')) return
  const value = passwordDraft.value
  void run(() => save('Info', 'Password', value))
}
</script>

<template>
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
  </a-row>

  <a-row :gutter="24">
    <a-col :xs="24" :md="12">
      <a-form-item
        :validate-status="fieldError('Info', 'Id') ? 'error' : undefined"
        :help="fieldError('Info', 'Id')"
      >
        <template #label>
          <FieldLabelWithHint :text="t('account')" :hint="t('accountHint')" variant="form" />
        </template>
        <a-input
          v-model:value="accountDraft"
          size="large"
          autocomplete="off"
          :placeholder="t('accountPlaceholder')"
          :disabled="props.disabled"
          @blur="commitAccount"
          @press-enter="commitAccount"
        />
      </a-form-item>
    </a-col>
    <a-col :xs="24" :md="12">
      <a-form-item
        :validate-status="fieldError('Info', 'Password') ? 'error' : undefined"
        :help="fieldError('Info', 'Password')"
      >
        <template #label>
          <FieldLabelWithHint :text="t('password')" :hint="t('passwordHint')" variant="form" />
        </template>
        <a-input-password
          v-model:value="passwordDraft"
          size="large"
          autocomplete="off"
          :placeholder="t('passwordPlaceholder')"
          :disabled="props.disabled"
          @blur="commitPassword"
          @press-enter="commitPassword"
        />
      </a-form-item>
    </a-col>
  </a-row>

  <a-row v-if="isBilibili" :gutter="24">
    <a-col :xs="24" :md="12">
      <FieldInput
        :label="t('bilibiliAccount')"
        :value="config.Game?.BilibiliAccountName ?? ''"
        :error="fieldError('Game', 'BilibiliAccountName')"
        :disabled="props.disabled"
        @change="persist('BilibiliAccountName', $event)"
      />
    </a-col>
  </a-row>
</template>
