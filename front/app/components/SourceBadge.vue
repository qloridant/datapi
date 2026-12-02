<script setup lang="ts">
import type { Source } from '~~/user/api'

defineProps<{
  source: Source
  label: string
}>()

const ACCENTS: Record<Source, string> = {
  franceconnect: 'fr-badge--green-emeraude',
  apiparticulier: 'fr-badge--purple-glycine',
}
</script>

<template>
  <p
    class="fr-badge fr-badge--sm fr-badge--no-icon"
    :class="ACCENTS[source]"
  >
    {{ label }}
  </p>
</template>
