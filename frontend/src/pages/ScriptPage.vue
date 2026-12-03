<script setup lang="ts">
import ScriptPanel from '../features/script/ScriptPanel.vue'
import { providePanel, type HostPluginPanelContext } from '../shared/bridge'

const props = defineProps<{ panel: HostPluginPanelContext }>()
providePanel(props.panel)
</script>

<template>
  <div class="zzzod-page">
    <ScriptPanel :panel="panel" />
  </div>
</template>
