<script setup lang="ts">
import { DsfrFranceConnect } from '@gouvminint/vue-dsfr'

const title = 'Calculer avec mes données'

useHead({ title })
</script>

<template>
  <UiPageHeader
    :title="title"
    lead="Connectez-vous pour retrouver les données que les administrations ont déjà, et calculer vos droits sans les ressaisir."
  />
  <UiPageBody>
    <!-- the FranceConnect button has no action of its own: the form sends the browser to the login route of the API -->
    <form
      action="/user/auth/fc/login"
      method="get"
    >
      <DsfrFranceConnect />
    </form>
    <p class="fr-hint-text fr-mt-2w fr-mb-0">
      Ce service emploie l’environnement de test de FranceConnect.
    </p>
  </UiPageBody>
</template>
