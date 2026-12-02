<script setup lang="ts">
import type { JsonFormsRendererRegistryEntry, JsonSchema } from '@jsonforms/core'
import type { UserForm } from '~~/user/fields'
import { DsfrButton } from '@gouvminint/vue-dsfr'
import { rankWith } from '@jsonforms/core'
import { JsonForms } from '@jsonforms/vue'
import { createAjv2020, dsfrI18n, dsfrRenderers } from '@shallowred/jsonforms-vue-dsfr'
import { markRaw, ref } from 'vue'
import BadgedControl from './BadgedControl.vue'

const props = defineProps<{
  form: UserForm
  pending: boolean
}>()

const emit = defineEmits<{
  submit: [answers: Record<string, unknown>]
}>()

const renderers: JsonFormsRendererRegistryEntry[] = [
  ...dsfrRenderers,
  // ranked above the renderers of the DSFR, which take the control once its badge is displayed
  {
    tester: rankWith(100, uischema => Boolean(uischema.options?.badge)),
    renderer: markRaw(BadgedControl),
  },
]

const ajv = createAjv2020()
const answers = ref(props.form.answers)
const invalid = ref(false)
const validationMode = ref<'ValidateAndHide' | 'ValidateAndShow'>('ValidateAndHide')

function onChange(event: { data: Record<string, unknown>, errors?: unknown[] }) {
  answers.value = event.data
  invalid.value = (event.errors?.length ?? 0) > 0
}

function submit() {
  validationMode.value = 'ValidateAndShow'
  if (!invalid.value) {
    emit('submit', answers.value)
  }
}
</script>

<template>
  <form
    novalidate
    @submit.prevent="submit"
  >
    <section
      v-if="form.recovered.length > 0"
      class="fr-mb-4w"
    >
      <h2 class="fr-h5">
        Données récupérées
      </h2>
      <p class="fr-text--sm">
        Les administrations ont déjà ces données : vous n’avez pas à les saisir.
      </p>
      <DataList :items="form.recovered">
        <template #badge="{ item }">
          <SourceBadge
            :source="item.source"
            :label="item.sourceLabel"
          />
        </template>
      </DataList>
    </section>
    <JsonForms
      :data="answers"
      :schema="form.schema as JsonSchema"
      :uischema="form.uischema"
      :renderers="renderers"
      :ajv="ajv"
      :i18n="dsfrI18n"
      :validation-mode="validationMode"
      @change="onChange"
    />
    <DsfrButton
      class="fr-mt-2w"
      type="submit"
      label="Calculer"
      :disabled="pending"
    />
  </form>
</template>
