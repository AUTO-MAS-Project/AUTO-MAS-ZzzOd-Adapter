<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { DeleteOutlined, ReloadOutlined, RollbackOutlined } from '@ant-design/icons-vue'
import { NoData, SectionCard, StatusChip } from '@auto-mas/ui'
import { usePanel, type Option } from './bridge'

type Slot = {
  idx: number
  kind: 'native' | 'mas' | 'orphan'
  has_dir: boolean
  size: number
  owners: { userId: string; scriptName: string; userName: string }[]
}
type Recycle = {
  slot: number
  ts: string
  kind: 'slot' | 'mas'
  files: number
  size: number
  path: string
}

const { disabled, working, locale, t, context, get, post, run, confirm, notify } = usePanel()
const collapsed = ref(true)
const slots = ref<Slot[]>([])
const recycle = ref<Recycle[]>([])
const loaded = ref(false)
const restoring = ref<Recycle>()
const users = ref<Option[]>([])
const user = ref<string | undefined>(undefined)
const name = ref('')
const target = ref<'existing' | 'new'>('existing')

const orphanCount = computed(() => slots.value.filter(slot => slot.kind === 'orphan').length)
const kinds: Record<Slot['kind'], string> = {
  native: 'slotKindNative',
  mas: 'slotKindMas',
  orphan: 'slotKindOrphan',
}
const kindTones: Record<Slot['kind'], 'neutral' | 'info' | 'warning'> = {
  native: 'neutral',
  mas: 'info',
  orphan: 'warning',
}

const slotColumns = computed(() => [
  { title: t('slotColIdx'), dataIndex: 'idx', key: 'idx', width: 72 },
  { title: t('slotColKind'), dataIndex: 'kind', key: 'kind' },
  { title: t('slotColOwner'), dataIndex: 'owners', key: 'owners' },
  { title: t('slotColDir'), dataIndex: 'has_dir', key: 'has_dir', width: 72 },
  { title: t('slotColSize'), dataIndex: 'size', key: 'size', width: 108 },
])

async function refresh() {
  const [slotsResponse, recycleResponse] = await Promise.all([
    get<{ data: Slot[] }>('slots'),
    get<{ data: Recycle[] }>('recycle'),
  ])
  slots.value = slotsResponse.data
  recycle.value = recycleResponse.data
  loaded.value = true
}

watch(collapsed, isCollapsed => {
  if (!isCollapsed && !loaded.value) void run(refresh)
})

function clean() {
  void run(async () => {
    if (!(await confirm(t('slotsCleanConfirm', { count: orphanCount.value }), true))) return
    const result = await post<{ data: number[] }>('slots/clean')
    notify('success', t('slotsCleanDone', { count: result.data.length }))
    await refresh()
  })
}

function clear() {
  void run(async () => {
    const size = formatSize(recycle.value.reduce((total, entry) => total + entry.size, 0))
    if (!(await confirm(t('recycleClearConfirm', { count: recycle.value.length, size }), true)))
      return
    const result = await post<{ data: number }>('recycle/clear')
    restoring.value = undefined
    notify('success', t('recycleClearDone', { count: result.data }))
    await refresh()
  })
}

function select(entry: Recycle) {
  void run(async () => {
    users.value = (await context<{ users: Option[] }>()).users
    target.value = users.value.length ? 'existing' : 'new'
    user.value = undefined
    name.value = t('recycleRestoreNewUserNameDefault')
    restoring.value = entry
  })
}

function restore(entry: Recycle) {
  void run(async () => {
    if (!(await confirm(t('recycleRestoreConfirm', { slot: entry.slot }), true))) return
    await post('recycle/restore', {
      slot: entry.slot,
      ts: entry.ts,
      ...(target.value === 'existing'
        ? { targetUser: user.value ?? '' }
        : { newUserName: name.value.trim() }),
    })
    restoring.value = undefined
    notify('success', t('recycleRestoreDone'))
    await refresh()
  })
}

function formatSize(size: number) {
  return new Intl.NumberFormat(locale.value || 'zh-CN', {
    style: 'unit',
    unit: 'kilobyte',
    maximumFractionDigits: 1,
  }).format(size / 1024)
}
</script>

<template>
  <SectionCard variant="plain" :title="t('slotsManage')" collapsible v-model:collapsed="collapsed">
    <div class="zzzod-toolbar">
      <a-button size="small" :disabled="working" :loading="working" @click="run(refresh)">
        <template #icon><ReloadOutlined /></template>
        {{ t('slotsRefresh') }}
      </a-button>
      <a-button size="small" danger :disabled="disabled || !orphanCount" @click="clean">
        <template #icon><DeleteOutlined /></template>
        {{ t('slotsClean') }}
      </a-button>
    </div>

    <a-table
      v-if="slots.length"
      :data-source="slots"
      :columns="slotColumns"
      :pagination="false"
      size="small"
      row-key="idx"
      :scroll="{ y: 360 }"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.key === 'kind'">
          <a-space size="small" wrap>
            <StatusChip
              :tone="kindTones[(record as Slot).kind]"
              :label="t(kinds[(record as Slot).kind])"
            />
            <a-tag
              v-if="(record as Slot).kind === 'native' && (record as Slot).owners.length"
              color="error"
            >
              {{ t('slotNativeConflict') }}
            </a-tag>
          </a-space>
        </template>
        <template v-else-if="column.key === 'owners'">
          {{
            (record as Slot).owners
              .map(owner => owner.scriptName + ' / ' + owner.userName)
              .join(', ') || '–'
          }}
        </template>
        <template v-else-if="column.key === 'has_dir'">
          {{ t((record as Slot).has_dir ? 'slotHasDir' : 'slotNoDir') }}
        </template>
        <template v-else-if="column.key === 'size'">
          {{ formatSize((record as Slot).size) }}
        </template>
      </template>
    </a-table>
    <NoData v-else-if="loaded" :description="t('slotEmpty')" />

    <div class="zzzod-recycle-block">
      <div class="zzzod-actions">
        <span class="zzzod-section-subtitle">{{ t('slotTabRecycle') }}</span>
        <a-button size="small" danger :disabled="disabled || !recycle.length" @click="clear">
          <template #icon><DeleteOutlined /></template>
          {{ t('recycleClear') }}
        </a-button>
      </div>

      <NoData v-if="loaded && !recycle.length" :description="t('recycleEmpty')" />
      <div v-else-if="recycle.length" class="zzzod-scroll-list">
        <div v-for="entry in recycle" :key="entry.path" class="zzzod-list-card">
          <div class="zzzod-list-header">
            <div class="zzzod-list-meta">
              <span class="zzzod-list-title">{{ t('recycleColSlot') }} {{ entry.slot }}</span>
              <a-tag color="default">
                {{ t(entry.kind === 'mas' ? 'recycleKindMas' : 'recycleKindSlot') }}
              </a-tag>
              <span class="zzzod-muted">{{ entry.ts }}</span>
              <span class="zzzod-muted">
                {{ t('recycleColFiles') }} {{ entry.files }} · {{ formatSize(entry.size) }}
              </span>
            </div>
            <a-button
              v-if="entry.kind === 'slot'"
              size="small"
              :disabled="disabled"
              @click="select(entry)"
            >
              <template #icon><RollbackOutlined /></template>
              {{ t('recycleRestore') }}
            </a-button>
          </div>
          <code class="zzzod-code-path">{{ entry.path }}</code>
        </div>
      </div>

      <SectionCard
        v-if="restoring"
        variant="sub"
        :title="`${t('recycleRestore')} · ${restoring.ts}`"
        class="zzzod-sub-section"
      >
        <a-row :gutter="16">
          <a-col :xs="24" :md="12">
            <a-form-item>
              <template #label>
                <span class="zzzod-form-label">{{ t('restoreTarget') }}</span>
              </template>
              <a-select
                v-model:value="target"
                size="large"
                :disabled="disabled"
                style="width: 100%"
              >
                <a-select-option value="existing" :disabled="!users.length">
                  {{ t('recycleRestoreToUser') }}
                </a-select-option>
                <a-select-option value="new">
                  {{ t('recycleRestoreToNewUser') }}
                </a-select-option>
              </a-select>
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="12">
            <a-form-item v-if="target === 'existing'">
              <template #label>
                <span class="zzzod-form-label">{{ t('recycleRestoreToUser') }}</span>
              </template>
              <a-select
                v-model:value="user"
                size="large"
                :options="users"
                :placeholder="t('recycleRestoreUserPlaceholder')"
                :disabled="disabled"
                style="width: 100%"
              />
            </a-form-item>
            <a-form-item v-else>
              <template #label>
                <span class="zzzod-form-label">{{ t('recycleRestoreNewUserName') }}</span>
              </template>
              <a-input
                v-model:value="name"
                size="large"
                :disabled="disabled"
                allow-clear
              />
            </a-form-item>
          </a-col>
        </a-row>
        <a-space>
          <a-button
            type="primary"
            :disabled="disabled || (target === 'existing' ? !user : !name.trim())"
            :loading="working"
            @click="restore(restoring)"
          >
            {{ t('recycleRestore') }}
          </a-button>
          <a-button :disabled="working" @click="restoring = undefined">{{ t('cancel') }}</a-button>
        </a-space>
      </SectionCard>
    </div>
  </SectionCard>
</template>
