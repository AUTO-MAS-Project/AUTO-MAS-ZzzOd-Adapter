<script setup lang="ts">
import { DeclarativeGroup, GameBindingBlock } from '@auto-mas/blocks'
import ScriptPanel from '../features/script/ScriptPanel.vue'
import { providePanel, type HostPluginPanelContext } from '../shared/bridge'

const props = defineProps<{ panel: HostPluginPanelContext }>()
providePanel(props.panel)
</script>

<template>
  <div class="zzzod-page">
    <DeclarativeGroup :panel="panel" :groups="['Info']" />
    <GameBindingBlock :panel="panel" />
    <ScriptPanel />
  </div>
</template>
