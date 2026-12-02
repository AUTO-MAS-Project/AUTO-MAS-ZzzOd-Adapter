<script setup lang="ts">
import UserPanel from '../features/user/UserPanel.vue'
import { providePanel, type HostPluginPanelContext } from '../shared/bridge'

const props = defineProps<{ panel: HostPluginPanelContext }>()
providePanel(props.panel)
</script>

<template>
  <UserPanel :panel="panel" />
</template>
