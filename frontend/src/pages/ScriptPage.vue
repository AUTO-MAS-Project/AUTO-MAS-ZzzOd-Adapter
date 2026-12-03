<script setup lang="ts">
import { DeclarativeGroup, GameBindingBlock } from '@auto-mas/blocks'
import ScriptPanel from '../features/script/ScriptPanel.vue'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'

const props = defineProps<{ panel: PluginPanelContext }>()
const panel = usePanel(props.panel)
</script>

<template>
  <div class="zzzod-page">
    <DeclarativeGroup :panel="panel" :groups="['Info']" />
    <GameBindingBlock :panel="panel" />
    <ScriptPanel :panel="panel" />
  </div>
</template>
