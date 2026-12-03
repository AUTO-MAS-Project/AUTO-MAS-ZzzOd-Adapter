<script setup lang="ts">
import { inject, computed, onMounted, ref } from 'vue'
import { AppModal } from '@auto-mas/ui'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { translatePanelLabel } from '../../shared/panelLabels'
import { operationFeedbackKey } from '../../shared/operationFeedback'
import { zzzodRequests } from '../../shared/zzzodRequests'
import FieldInput from './FieldInput.vue'
import PlanList from './PlanList.vue'
import type { Category, Plan, Task, TaskConfigField } from '../../shared/types'

const props = defineProps<{ panel: PluginPanelContext; task: Task; instanceIdx?: number }>()
const emit = defineEmits<{ close: [] }>()
const panel = usePanel(props.panel)
const t = (key: string, params?: Record<string, string | number>) => translatePanelLabel(panel, key, params)
const feedback = inject(operationFeedbackKey)
if (!feedback) throw new Error('Missing ZZZ-OD operation feedback')
const { working, run, report } = feedback
const disabled = computed(() => panel.locked.value || panel.busy.value || working.value)
const { get, post } = zzzodRequests(panel)

const fields = ref<TaskConfigField[]>()
const categories = ref<Category[]>([])
const loading = ref(true)
const open = ref(true)

const planField = computed(() => fields.value?.find(field => field.type === 'plan_list'))
const otherFields = computed(() => fields.value?.filter(field => field.type !== 'plan_list') ?? [])
const planDraft = computed<Plan[]>({
  get: () => {
    const value = planField.value?.value
    return Array.isArray(value) ? (value as Plan[]) : []
  },
  set: value => {
    if (planField.value) planField.value.value = value
  },
})
const canSubmit = computed(
  () => Boolean(fields.value?.length) && !disabled.value && !working.value
)

onMounted(async () => {
  const { app_id: appId } = props.task
  try {
    const result = await get<{ fields: TaskConfigField[] }>('app-config', {
      appId,
      instanceIdx: props.instanceIdx,
    })
    if (result.fields.some(field => field.type === 'plan_list')) {
      categories.value = (await get<{ trainCategories: Category[] }>('options', { appId }))
        .trainCategories
    }
    fields.value = result.fields
  } catch (cause) {
    report(cause)
  } finally {
    loading.value = false
  }
})

function submit() {
  void run(async () => {
    if (!fields.value) return
    const values = Object.fromEntries(fields.value.map(field => [field.field, field.value]))
    await post('app-config/save', {
      appId: props.task.app_id,
      instanceIdx: props.instanceIdx,
      values,
    })
    emit('close')
    panel.notify('success', t('taskConfigSaved'))
  })
}

function setFieldValue(field: TaskConfigField, value: TaskConfigField['value']) {
  field.value = value
}
</script>

<template>
  <AppModal
    v-model:open="open"
    size="lg"
    :title="`${task.app_name} · ${t('taskSettings')}`"
    :submitting="working"
    :ok-text="t('save')"
    :cancel-text="t('cancel')"
    :ok-disabled="!canSubmit"
    @ok="submit"
    @cancel="emit('close')"
  >
    <a-spin v-if="loading" />
    <a-form v-else layout="vertical" class="zzzod-modal-body">
      <p v-if="planField" class="zzzod-modal-hint">{{ t('taskPlanHint') }}</p>
      <PlanList :panel="panel"
        v-if="planField"
        v-model="planDraft"
        :columns="planField.columns ?? []"
        :new-item="planField.newItem ?? {}"
        :categories="categories"
      />
      <FieldInput :panel="panel"
        v-for="field in otherFields"
        :key="field.field"
        :label="field.title"
        :value="field.type === 'bool' ? Boolean(field.value) : (field.value as string | number | null)"
        :type="field.type === 'number' ? 'number' : undefined"
        :options="field.type === 'select' || field.type === 'team' ? field.options : undefined"
        :disabled="working"
        @change="setFieldValue(field, $event)"
      />
    </a-form>
  </AppModal>
</template>
