<script setup lang="ts">
import {
  ArrowDownOutlined,
  ArrowUpOutlined,
  DeleteOutlined,
  PlusOutlined,
} from '@ant-design/icons-vue'
import { computed, inject } from 'vue'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import type { Value, Option } from '../../shared/types'
import { operationFeedbackKey } from '../../shared/operationFeedback'
import FieldInput from './FieldInput.vue'
import type { Category, Plan, PlanColumn } from '../../shared/types'

const props = defineProps<{ panel: PluginPanelContext; columns: PlanColumn[]; newItem: Plan; categories: Category[] }>()
const plans = defineModel<Plan[]>({ required: true })
const panel = usePanel(props.panel)
const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)
const feedback = inject(operationFeedbackKey)
if (!feedback) throw new Error('Missing ZZZ-OD operation feedback')
const { working } = feedback
const disabled = computed(() => panel.locked.value || panel.busy.value || working.value)

const categoryOf = (plan: Plan) =>
  props.categories.find(category => category.name === plan.category_name)
const missionTypeOf = (plan: Plan) =>
  categoryOf(plan)?.mission_types.find(type => type.name === plan.mission_type_name)

function optionsFor(column: PlanColumn, plan: Plan): Option[] | undefined {
  if (column.type !== 'cascade') return column.options
  if (column.field === 'mission_type_name') {
    return (categoryOf(plan)?.mission_types ?? []).map(item => ({
      value: item.name,
      label: item.display,
    }))
  }
  if (column.field === 'mission_name') {
    return (missionTypeOf(plan)?.missions ?? []).map(item => ({
      value: item.name,
      label: item.display,
    }))
  }
  return props.categories.map(item => ({ value: item.name, label: item.label }))
}

function visibleColumns(plan: Plan) {
  return props.columns.filter(column => {
    if (column.type === 'cascade' && !optionsFor(column, plan)?.length) return false
    const conditions = Array.isArray(column.showWhen)
      ? column.showWhen
      : column.showWhen
        ? [column.showWhen]
        : []
    return conditions.every(
      ({ field, value, not }) => (String(plan[field] ?? '') === value) !== !!not
    )
  })
}

function update(plan: Plan, field: string, value: Value) {
  plan[field] = value
  if (field === 'category_name') {
    plan.mission_type_name = categoryOf(plan)?.mission_types[0]?.name ?? ''
  }
  if (field === 'category_name' || field === 'mission_type_name') {
    plan.mission_name = missionTypeOf(plan)?.missions[0]?.name ?? null
  }
}

function move(from: number, to: number) {
  const list = [...plans.value]
  list.splice(to, 0, list.splice(from, 1)[0])
  plans.value = list
}

function remove(index: number) {
  plans.value = plans.value.filter((_, item) => item !== index)
}

function add() {
  plans.value = [...plans.value, { ...props.newItem, run_times: 0 }]
}
</script>

<template>
  <div class="zzzod-stack">
    <div v-for="(plan, index) in plans" :key="index" class="zzzod-list-card">
      <a-row :gutter="16">
        <a-col v-for="column in visibleColumns(plan)" :key="column.field" :xs="24" :md="12">
          <FieldInput :panel="panel"
            :label="column.title"
            :value="(plan[column.field] ?? null) as Value"
            :type="column.type === 'number' ? 'number' : undefined"
            :options="optionsFor(column, plan)"
            :disabled="disabled"
            @change="update(plan, column.field, $event)"
          />
        </a-col>
      </a-row>

      <div class="zzzod-plan-footer">
        <a-tag color="default">{{ t('planRunTimes', { count: Number(plan.run_times) || 0 }) }}</a-tag>
        <a-space size="small">
          <a-button
            size="small"
            :disabled="disabled || !index"
            :aria-label="t('moveUp')"
            @click="move(index, index - 1)"
          >
            <template #icon><ArrowUpOutlined /></template>
          </a-button>
          <a-button
            size="small"
            :disabled="disabled || index === plans.length - 1"
            :aria-label="t('moveDown')"
            @click="move(index, index + 1)"
          >
            <template #icon><ArrowDownOutlined /></template>
          </a-button>
          <a-button size="small" danger :disabled="disabled" @click="remove(index)">
            <template #icon><DeleteOutlined /></template>
            {{ t('planDelete') }}
          </a-button>
        </a-space>
      </div>
    </div>

    <a-button type="dashed" block :disabled="disabled" @click="add">
      <template #icon><PlusOutlined /></template>
      {{ t('planAdd') }}
    </a-button>
  </div>
</template>
