import { routes } from '~~/routes'

export default defineAppConfig({
  siteName: 'datapi',
  navigation: [
    { text: 'Calculer avec mes données', to: routes.userAlgorithms },
  ],
})
