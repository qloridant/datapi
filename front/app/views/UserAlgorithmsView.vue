<script setup lang="ts">
import type { DataGroup } from '~~/user/data'
import type { UiCard } from '#layers/web/shared/types/ui'
import { DsfrAlert } from '@gouvminint/vue-dsfr'
import { onMounted, ref } from 'vue'
import { userExecutePath } from '~~/routes'
import { fetchAlgorithms, fetchApiParticulier, fetchPivotData, SessionRequired } from '~~/user/api'
import { presentAlgorithm, presentPivotData, presentQuotientFamilial } from '~~/user/data'

const title = 'Mes algorithmes'

useHead({ title })

const groups = ref<DataGroup[]>([])
const cards = ref<UiCard[] | null>(null)
const unavailable = ref(false)

onMounted(async () => {
  try {
    const [pivot, apiParticulier, algorithms] = await Promise.all([
      fetchPivotData(),
      fetchApiParticulier(),
      fetchAlgorithms(),
    ])
    groups.value = [
      presentPivotData(pivot),
      presentQuotientFamilial(apiParticulier),
    ].filter(group => group !== null)
    cards.value = algorithms.map(presentAlgorithm).map(({ id, ...card }) => ({
      ...card,
      to: userExecutePath(id),
    }))
  }
  catch (error) {
    unavailable.value = !(error instanceof SessionRequired)
  }
})
</script>

<template>
  <UiPageHeader
    :title="title"
    lead="Calculez vos droits avec les données que les administrations ont déjà."
  />
  <UiPageBody>
    <DsfrAlert
      v-if="unavailable"
      type="error"
      title="Service indisponible"
      description="Le service ne répond pas. Réessayez plus tard."
    />
    <section v-if="cards">
      <h2>Vos données</h2>
      <div class="fr-grid-row fr-grid-row--gutters">
        <div
          v-for="group in groups"
          :key="group.title"
          class="fr-col-12 fr-col-md-6"
        >
          <h3 class="fr-h6 fr-mb-1w">
            {{ group.title }}
          </h3>
          <SourceBadge
            class="fr-mb-2w"
            :source="group.source"
            :label="group.sourceLabel"
          />
          <DataList :items="group.items" />
        </div>
      </div>
      <a
        class="fr-btn fr-btn--tertiary fr-btn--sm fr-btn--icon-left fr-icon-logout-box-r-line"
        href="/user/logout"
      >Se déconnecter</a>
    </section>
    <section
      v-if="cards"
      class="fr-mt-6w"
    >
      <h2>Algorithmes disponibles</h2>
      <UiCardList
        v-if="cards.length > 0"
        :cards="cards"
      />
      <p v-else>
        Aucun algorithme n’est proposé pour le moment.
      </p>
    </section>
  </UiPageBody>
</template>
