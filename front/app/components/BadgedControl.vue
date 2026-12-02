<script setup lang="ts">
import type { ControlElement } from '@jsonforms/core'
import { DispatchRenderer, rendererProps } from '@jsonforms/vue'
import { computed } from 'vue'

const props = defineProps(rendererProps<ControlElement>())

const badge = computed(() => String(props.uischema.options?.badge))

// without its badge, the control goes to the renderer of its type
const control = computed<ControlElement>(() => {
  const { badge: _, ...options } = props.uischema.options ?? {}
  return { ...props.uischema, options }
})
</script>

<template>
  <div class="fr-mb-3w">
    <p class="fr-badge fr-badge--sm fr-badge--no-icon fr-badge--blue-cumulus fr-mb-1w">
      {{ badge }}
    </p>
    <DispatchRenderer
      :schema="schema"
      :uischema="control"
      :path="path"
      :enabled="enabled"
      :renderers="renderers"
      :cells="cells"
    />
  </div>
</template>
