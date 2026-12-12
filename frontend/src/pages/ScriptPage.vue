<script setup lang="ts">
import ScriptPanel from '../features/script/ScriptPanel.vue'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'

const props = defineProps<{ panel: PluginPanelContext }>()
const panel = usePanel(props.panel)
</script>

<template>
  <div class="zzzod-page">
    <ScriptPanel :panel="panel" />
  </div>
</template>
