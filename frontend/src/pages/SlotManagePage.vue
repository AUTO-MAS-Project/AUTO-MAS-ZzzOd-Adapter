<script setup lang="ts">
import SlotManager from '../features/slot/SlotManager.vue'
import { providePanel, type HostPluginPanelContext } from '../shared/bridge'

const props = defineProps<{ panel: HostPluginPanelContext }>()
providePanel(props.panel)
</script>

<template>
  <SlotManager />
</template>
