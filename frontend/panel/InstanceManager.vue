<script setup lang="ts">
import { computed, ref } from 'vue'
import { DeleteOutlined, PlusOutlined } from '@ant-design/icons-vue'
import { SectionCard, StatusChip } from '@auto-mas/ui'
import { usePanel } from './bridge'
import FieldInput from './FieldInput.vue'
import type { Instance } from './types'

const props = defineProps<{
  instances: Instance[]
  updateInstances: (instances: Instance[], added?: number) => Promise<void>
  disabled?: boolean
}>()
const { disabled: panelDisabled, working, t, post, run, confirm } = usePanel()
const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))
const collapsed = ref(true)
const name = ref('')

function update(path: string, instanceIdx: number, fields: object = {}) {
  void run(async () => {
    const result = await post<{ data: Instance[] }>('instances/' + path, {
      instanceIdx,
      ...fields,
    })
    await props.updateInstances(result.data)
  })
}

function add() {
  const trimmed = name.value.trim()
  if (!trimmed) return
  void run(async () => {
    const result = await post<{ data: Instance[] }>('instances/add', { name: trimmed })
    const added = result.data.find(
      item => !props.instances.some(previous => previous.idx === item.idx)
    )
    name.value = ''
    await props.updateInstances(result.data, added?.idx)
  })
}

function remove(instance: Instance) {
  void run(async () => {
    if (!(await confirm(t('deleteInstanceConfirm', { inst: instance.name }), true))) return
    const result = await post<{ data: Instance[] }>('instances/delete', {
      instanceIdx: instance.idx,
    })
    await props.updateInstances(result.data)
  })
}
</script>

<template>
  <SectionCard
    variant="sub"
    :title="t('instancesManage')"
    collapsible
    v-model:collapsed="collapsed"
    class="zzzod-sub-section"
  >
    <div class="zzzod-add-row" style="margin-bottom: 12px">
      <a-input
        v-model:value="name"
        size="large"
        :placeholder="t('instanceName')"
        :disabled="isDisabled"
        allow-clear
        @press-enter="add"
      />
      <a-button
        type="primary"
        size="large"
        :disabled="isDisabled || !name.trim()"
        :loading="working"
        @click="add"
      >
        <template #icon><PlusOutlined /></template>
        {{ t('addInstance') }}
      </a-button>
    </div>

    <div class="zzzod-scroll-list">
      <div v-for="item in instances" :key="item.idx" class="zzzod-list-card">
        <div class="zzzod-list-header">
          <div class="zzzod-list-meta">
            <span class="zzzod-list-title">{{ item.idx }} · {{ item.name }}</span>
            <StatusChip v-if="item.active" tone="success" :label="t('instanceActiveTag')" />
          </div>
          <a-space size="small">
            <a-button
              v-if="!item.active"
              size="small"
              :disabled="isDisabled"
              @click="update('set-active', item.idx)"
            >
              {{ t('setInstanceActive') }}
            </a-button>
            <a-button size="small" danger :disabled="isDisabled" @click="remove(item)">
              <template #icon><DeleteOutlined /></template>
              {{ t('deleteInstance') }}
            </a-button>
          </a-space>
        </div>

        <a-row :gutter="16">
          <a-col :xs="24" :md="12">
            <FieldInput
              :label="t('renameInstance')"
              :value="item.name"
              :disabled="isDisabled"
              @change="update('rename', item.idx, { name: String($event).trim() })"
            />
          </a-col>
          <a-col :xs="24" :md="12" class="zzzod-stack">
            <FieldInput
              :label="t('instanceActiveInOd')"
              :value="item.active_in_od"
              :disabled="isDisabled"
              @change="update('active-in-od', item.idx, { activeInOd: $event })"
            />
            <FieldInput
              :label="t('instanceForceLoginSwitch')"
              :value="item.force_login_before_run"
              :disabled="isDisabled"
              @change="update('force-login', item.idx, { forceLogin: $event })"
            />
          </a-col>
        </a-row>
      </div>
    </div>
  </SectionCard>
</template>
