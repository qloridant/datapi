<script setup lang="ts" generic="T extends { label: string, value: string }">
defineProps<{
  items: T[]
}>()
</script>

<template>
  <dl class="fr-pl-0 fr-mb-0">
    <template
      v-for="item in items"
      :key="item.label"
    >
      <dt class="fr-grid-row fr-grid-row--middle fr-text--sm fr-mb-0">
        <span class="fr-mr-1w">{{ item.label }}</span>
        <slot
          name="badge"
          :item="item"
        />
      </dt>
      <dd class="fr-text--bold fr-pl-0 fr-mb-2w">
        {{ item.value }}
      </dd>
    </template>
  </dl>
</template>
