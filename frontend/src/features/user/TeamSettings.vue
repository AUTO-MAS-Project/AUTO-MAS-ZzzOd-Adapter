<script setup lang="ts">
import { inject, computed, onMounted, ref, watch } from 'vue'
import { ReloadOutlined, SaveOutlined } from '@ant-design/icons-vue'
import { SectionCard } from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import type { Option } from '../../shared/types'
import { operationFeedbackKey } from '../../shared/operationFeedback'
import { zzzodRequests } from '../../shared/zzzodRequests'
import FieldInput from './FieldInput.vue'
import type { TeamConfig } from '../../shared/types'

const props = defineProps<{ panel: PluginPanelContext; instanceIdx?: number; disabled?: boolean }>()
const panel = usePanel(props.panel)
const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)
const feedback = inject(operationFeedbackKey)
if (!feedback) throw new Error('Missing ZZZ-OD operation feedback')
const { working, run } = feedback
const panelDisabled = computed(() => panel.locked.value || panel.busy.value || working.value)
const revision = panel.configRevision
const { get, post } = zzzodRequests(panel)
const collapsed = ref(true)
const data = ref<TeamConfig>()
const baseline = ref('')
let teamVersion = 0
const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))
const dirty = computed(
  () => Boolean(data.value && JSON.stringify(data.value.teams) !== baseline.value)
)
const agents = computed<Option[]>(() => [
  { value: 'unknown', label: t('teamAgentEmpty') },
  ...(data.value?.agentOptions ?? []).filter(item => item.value !== 'unknown'),
])

async function reload() {
  const version = ++teamVersion
  const instanceIdx = props.instanceIdx
  const result = await get<TeamConfig>('teams', { instanceIdx })
  if (version !== teamVersion || instanceIdx !== props.instanceIdx) return
  for (const team of result.teams) {
    team.agents = Array.from({ length: 3 }, (_, index) => team.agents[index] || 'unknown')
  }
  data.value = result
  baseline.value = JSON.stringify(result.teams)
}

watch(collapsed, isCollapsed => {
  if (!isCollapsed && !data.value) void run(reload)
})

watch(revision, () => {
  if (dirty.value) return
  data.value = undefined
  if (!collapsed.value) void run(reload)
})

watch(
  () => props.instanceIdx,
  () => {
    data.value = undefined
    baseline.value = ''
    if (!collapsed.value) void run(reload)
  }
)

onMounted(() => {
  if (!collapsed.value) void run(reload)
})

function save() {
  void run(async () => {
    if (!data.value) return
    const teams = data.value.teams.map(team => ({
      name: team.name,
      autoBattle: team.autoBattle,
      agent_id_list: team.agents,
    }))
    await post('teams/save', { instanceIdx: props.instanceIdx, teams })
    await reload()
    panel.notify('success', t('teamsSaved'))
  })
}
</script>

<template>
  <SectionCard
    variant="sub"
    :title="t('predefinedTeams')"
    collapsible
    v-model:collapsed="collapsed"
    class="zzzod-sub-section"
  >
    <div class="zzzod-toolbar">
      <a-button size="small" :loading="working" :disabled="isDisabled" @click="run(reload)">
        <template #icon><ReloadOutlined /></template>
        {{ t('slotsRefresh') }}
      </a-button>
      <a-button
        type="primary"
        size="small"
        :disabled="isDisabled || !dirty"
        :loading="working"
        @click="save"
      >
        <template #icon><SaveOutlined /></template>
        {{ t('teamsSaveButton') }}
      </a-button>
    </div>

    <div v-if="data" class="zzzod-scroll-list">
      <div v-for="team in data.teams" :key="team.idx" class="zzzod-list-card">
        <a-row :gutter="16">
          <a-col :xs="24" :md="12">
            <FieldInput :panel="panel"
              :label="`${team.idx + 1} · ${t('teamName')}`"
              :value="team.name"
              :disabled="isDisabled"
              @change="team.name = String($event)"
            />
          </a-col>
          <a-col :xs="24" :md="12">
            <FieldInput :panel="panel"
              :label="t('teamBattleConfig')"
              :value="team.autoBattle"
              :options="data.autoBattle"
              :disabled="isDisabled"
              @change="team.autoBattle = String($event)"
            />
          </a-col>
        </a-row>
        <a-row :gutter="16">
          <a-col v-for="(agent, index) in team.agents" :key="index" :xs="24" :md="8">
            <FieldInput :panel="panel"
              :label="t('teamAgent', { count: index + 1 })"
              :value="agent"
              :options="agents"
              :disabled="isDisabled"
              @change="team.agents[index] = String($event)"
            />
          </a-col>
        </a-row>
      </div>
    </div>
  </SectionCard>
</template>
