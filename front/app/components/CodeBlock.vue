<script setup lang="ts">
import type { CodeLanguage } from '~/utils/highlighter'
import { computed } from 'vue'
import { highlight } from '~/utils/highlighter'

const props = defineProps<{
  code: string
  language: CodeLanguage
}>()

const html = computed(() => highlight(props.code, props.language))
</script>

<template>
  <!-- eslint-disable-next-line vue/no-v-html -- shiki escapes the code it colours -->
  <pre class="code-block fr-m-0 fr-p-2w"><code v-html="html" /></pre>
</template>

<style scoped>
.code-block {
  background-color: var(--background-alt-grey);
  border-radius: 0.25rem;
  font-size: 0.75rem;
  line-height: 1.5;
  overflow: auto;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
