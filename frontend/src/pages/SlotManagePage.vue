<script setup lang="ts">
import SlotManager from '../features/slot/SlotManager.vue'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'

const props = defineProps<{ panel: PluginPanelContext }>()
const panel = usePanel(props.panel)
</script>

<template>
  <SlotManager :panel="panel" />
</template>
