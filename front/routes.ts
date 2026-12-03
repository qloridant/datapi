export const routes = {
  userLogin: '/user/login',
  userAlgorithms: '/user/algorithms',
  userExecute: '/user/execute/:manifest',
} as const

export function userExecutePath(manifest: string): string {
  return routes.userExecute.replace(':manifest', encodeURIComponent(manifest))
}
