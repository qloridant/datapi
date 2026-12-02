<script setup lang="ts">
import type { AlgorithmDetail } from '~~/user/api'
import type { UserForm } from '~~/user/fields'
import type { Demarche } from '~~/user/result'
import type { CalculationResult } from '#layers/web/calculation/results'
import type { UiBreadcrumbProps } from '#layers/web/shared/types/ui'
import { DsfrAlert, DsfrButton } from '@gouvminint/vue-dsfr'
import { computed, onMounted, ref } from 'vue'
import { routes } from '~~/routes'
import { ApiError, executeAlgorithm, fetchAlgorithm, SessionRequired } from '~~/user/api'
import { openDemarche } from '~~/user/demarche'
import { toUserForm } from '~~/user/fields'
import { presentMainValue, toDemarche } from '~~/user/result'
import { presentResults } from '#layers/web/calculation/results'

const identifier = String(useRoute().params.manifest)

const algorithm = ref<AlgorithmDetail | null>(null)
const form = ref<UserForm | null>(null)
const loadError = ref<string | null>(null)

const title = computed(() => algorithm.value?.title ?? identifier)
const breadcrumb = computed<UiBreadcrumbProps>(() => ({
  links: [
    { label: 'Mes algorithmes', to: routes.userAlgorithms },
  ],
  current: title.value,
}))

useHead({ title })

onMounted(async () => {
  try {
    const detail = await fetchAlgorithm(identifier)
    algorithm.value = detail
    form.value = toUserForm(detail.manifest.input_schema, detail.field_metadata)
  }
  catch (error) {
    if (!(error instanceof SessionRequired)) {
      loadError.value = error instanceof ApiError && error.status === 404
        ? 'Cet algorithme n’existe pas ou n’est plus proposé.'
        : 'Le service ne répond pas. Réessayez plus tard.'
    }
  }
})

const pending = ref(false)
const executionError = ref<string | null>(null)
const mainValue = ref<string | null>(null)
const results = ref<CalculationResult[]>([])
const demarche = ref<Demarche | null>(null)
const answer = ref<string | null>(null)

async function execute(answers: Record<string, unknown>) {
  pending.value = true
  executionError.value = null
  answer.value = null
  try {
    const execution = await executeAlgorithm(identifier, answers)
    if (execution.status !== 'success' || !execution.output) {
      executionError.value = 'L’algorithme ne donne pas de résultat pour ces informations.'
      return
    }
    mainValue.value = presentMainValue(execution.output)
    results.value = presentResults(algorithm.value?.manifest.output_schema, execution.output)
    demarche.value = toDemarche(execution.output)
    answer.value = JSON.stringify(execution.output, null, 2)
  }
  catch (error) {
    if (!(error instanceof SessionRequired)) {
      executionError.value = error instanceof ApiError && error.status === 400
        ? 'Le service a refusé ces informations. Vérifiez-les puis relancez le calcul.'
        : 'Le service ne répond pas. Réessayez plus tard.'
    }
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <article>
    <UiPageHeader
      :title="title"
      :lead="algorithm?.description"
      :breadcrumb="breadcrumb"
    />
    <UiPageBody>
      <DsfrAlert
        v-if="loadError"
        type="error"
        title="Algorithme indisponible"
        :description="loadError"
      />
      <div
        v-if="form"
        class="fr-grid-row fr-grid-row--gutters"
      >
        <div class="fr-col-12 fr-col-lg-7">
          <FormFrame>
            <UserRuleForm
              :form="form"
              :pending="pending"
              @submit="execute"
            />
          </FormFrame>
        </div>
        <div class="fr-col-12 fr-col-lg-5">
          <h2 class="fr-h5">
            Résultat
          </h2>
          <!-- a live region present before the result, so that screen readers announce it -->
          <div role="status">
            <div
              v-if="answer"
              class="fr-callout"
            >
              <p
                v-if="mainValue"
                class="fr-callout__title"
              >
                {{ mainValue }}
              </p>
              <DataList
                v-if="results.length > 0"
                class="fr-callout__text"
                :items="results"
              />
              <DsfrButton
                v-if="demarche"
                label="Démarrer la démarche"
                icon="fr-icon-external-link-line"
                icon-right
                @click="openDemarche(demarche)"
              />
            </div>
            <p
              v-else-if="!executionError"
              class="fr-text--sm fr-text-mention--grey"
            >
              Lancez le calcul pour afficher le résultat.
            </p>
          </div>
          <!-- out of the live region: a screen reader announces the result, without the whole answer -->
          <template v-if="answer">
            <h3 class="fr-h6 fr-mb-1w">
              Réponse de l’API
            </h3>
            <CodeBlock
              :code="answer"
              language="json"
            />
          </template>
          <DsfrAlert
            v-if="executionError"
            alert
            type="error"
            title="Le calcul n’a pas abouti"
            :description="executionError"
          />
        </div>
      </div>
    </UiPageBody>
  </article>
</template>
