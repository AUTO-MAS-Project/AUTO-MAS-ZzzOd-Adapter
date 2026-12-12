<script setup lang="ts">
import { selectPopupProps } from '../../shared/selectProps'
import { inject, computed, ref, watch } from 'vue'
import { CaretRightOutlined, QuestionCircleOutlined } from '@ant-design/icons-vue'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import type { Option } from '../../shared/types'
import { operationFeedbackKey } from '../../shared/operationFeedback'
import { zzzodRequests } from '../../shared/zzzodRequests'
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
  <div class="predefined-teams">
    <div class="teams-header">
      <button
        type="button"
        class="teams-toggle"
        :aria-expanded="!collapsed"
        :disabled="collapsed && isDisabled"
        @click="collapsed = !collapsed"
      >
        <CaretRightOutlined class="teams-caret" :class="{ expanded: !collapsed }" />
        <span class="teams-title">{{ t('predefinedTeams') }}</span>
      </button>
      <a-tooltip :title="t('predefinedTeamsHint')">
        <QuestionCircleOutlined class="teams-help" />
      </a-tooltip>
      <a-button
        v-if="!collapsed"
        size="small"
        type="primary"
        class="teams-save"
        :loading="working"
        :disabled="isDisabled || !dirty"
        @click="save"
      >
        {{ t('teamsSaveButton') }}
      </a-button>
    </div>

    <a-spin v-if="!collapsed" :spinning="working && !data">
      <div v-if="data" class="team-list">
        <div v-for="team in data.teams" :key="team.idx" class="team-block">
          <div class="team-row-top">
            <span class="team-idx">{{ team.idx + 1 }}</span>
            <a-input
              v-model:value="team.name"
              :placeholder="t('teamName')"
              :aria-label="t('teamName')"
              :disabled="isDisabled"
              class="team-name-input"
            />
            <span class="team-field-label">{{ t('teamBattleConfig') }}</span>
            <a-select
              v-bind="selectPopupProps"
              v-model:value="team.autoBattle"
              :options="data.autoBattle"
              :aria-label="t('teamBattleConfig')"
              :disabled="isDisabled"
              class="team-auto-select"
              show-search
              option-filter-prop="label"
            />
          </div>
          <div class="team-row-agents">
            <a-select
              v-bind="selectPopupProps"
              v-for="(_, index) in team.agents"
              :key="index"
              v-model:value="team.agents[index]"
              :options="agents"
              :aria-label="t('teamAgent', { count: index + 1 })"
              :disabled="isDisabled"
              class="team-agent-select"
              show-search
              option-filter-prop="label"
            />
          </div>
        </div>
      </div>
    </a-spin>
  </div>
</template>

<style scoped>
/* 任务配置卡底部折叠区块 */
.predefined-teams {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--ant-color-border-secondary);
}

.teams-header,
.teams-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
}

.teams-toggle {
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.teams-toggle:disabled {
  cursor: not-allowed;
}

.teams-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--ant-color-text);
}

.teams-caret {
  font-size: 12px;
  color: var(--ant-color-text-tertiary);
  transition: transform 0.2s;
}

.teams-caret.expanded {
  transform: rotate(90deg);
}

.teams-help {
  color: var(--ant-color-text-tertiary);
  font-size: 13px;
}

/* 保存按钮：手动保存（编辑不即时落盘） */
.teams-save {
  margin-left: auto;
}

/* 一行两个编队块 */
.team-list {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.team-block {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 12px 14px;
  border: 1px solid var(--ant-color-border-secondary);
  border-radius: 8px;
  background: var(--ant-color-fill-quaternary);
}

.team-row-top {
  display: flex;
  align-items: center;
  gap: 10px;
}

.team-row-agents {
  display: flex;
  align-items: center;
  gap: 10px;
}

.team-row-agents .team-agent-select {
  flex: 1;
  min-width: 0;
}

.team-idx {
  min-width: 22px;
  text-align: center;
  font-size: 13px;
  color: var(--ant-color-text-tertiary);
  flex-shrink: 0;
}

.team-name-input {
  flex: 1;
  min-width: 0;
}

.team-field-label {
  font-size: 13px;
  color: var(--ant-color-text-secondary);
  white-space: nowrap;
  flex-shrink: 0;
}

.team-auto-select {
  width: clamp(90px, 35%, 170px);
  flex-shrink: 0;
}
@media (max-width: 1100px) {
  .team-list {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
