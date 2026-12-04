<script setup lang="ts">
import { BasicInfoBlock, NotifyBlock, ScriptHooksBlock } from '@auto-mas/blocks'
import UserPanel from '../features/user/UserPanel.vue'
import { providePanel, type HostPluginPanelContext } from '../shared/bridge'

const props = defineProps<{ panel: HostPluginPanelContext }>()
providePanel(props.panel)
</script>

<template>
  <div class="zzzod-page">
    <BasicInfoBlock :panel="panel" :extra-fields="['Id', 'Password']" />
    <UserPanel />
    <ScriptHooksBlock :panel="panel" />
    <NotifyBlock :panel="panel" />
  </div>
</template>
