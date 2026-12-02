<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ReloadOutlined, SaveOutlined } from '@ant-design/icons-vue'
import { SectionCard } from '@auto-mas/ui'
import { usePanel, type Option } from '../../shared/bridge'
import FieldInput from './FieldInput.vue'
import type { TeamConfig } from '../../shared/types'

const props = defineProps<{ instanceIdx?: number; disabled?: boolean }>()
const { disabled: panelDisabled, working, t, get, post, run, notify, revision } = usePanel()
const collapsed = ref(true)
const data = ref<TeamConfig>()
const baseline = ref('')
const isDisabled = computed(() => Boolean(props.disabled || panelDisabled.value))
const dirty = computed(
  () => Boolean(data.value && JSON.stringify(data.value.teams) !== baseline.value)
)
const agents = computed<Option[]>(() => [
  { value: 'unknown', label: t('teamAgentEmpty') },
  ...(data.value?.agentOptions ?? []).filter(item => item.value !== 'unknown'),
])

async function reload() {
  const result = await get<TeamConfig>('teams', { instanceIdx: props.instanceIdx })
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
    notify('success', t('teamsSaved'))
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
            <FieldInput
              :label="`${team.idx + 1} · ${t('teamName')}`"
              :value="team.name"
              :disabled="isDisabled"
              @change="team.name = String($event)"
            />
          </a-col>
          <a-col :xs="24" :md="12">
            <FieldInput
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
            <FieldInput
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
