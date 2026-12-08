import type { Demarche } from './result'
import { createPrefilledDossier } from './api'
import { isHttpsUrl } from './result'

interface Tab {
  opener: unknown
  location: { href: string }
}

// a browser blocks a tab opened after an await: the tab opens first and receives its address afterwards
export async function openDemarche(
  demarche: Demarche,
  openTab: () => Tab | null = () => window.open('', '_blank'),
  createDossier: typeof createPrefilledDossier = createPrefilledDossier,
): Promise<void> {
  const tab = openTab()
  const url = await resolveUrl(demarche, createDossier)
  if (tab) {
    // the address comes from the algorithm: the page it opens gets no handle on this one
    tab.opener = null
    tab.location.href = url
  }
}

async function resolveUrl(demarche: Demarche, createDossier: typeof createPrefilledDossier): Promise<string> {
  if (!demarche.prefill) {
    return demarche.url
  }
  try {
    const dossierUrl = await createDossier(demarche.prefill)
    return isHttpsUrl(dossierUrl)
      ? dossierUrl
      : demarche.url
  }
  catch {
    return demarche.url
  }
}
