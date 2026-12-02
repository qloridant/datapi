const DATE_FORMAT = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long', timeZone: 'UTC' })

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/

export function formatDate(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? value
    : DATE_FORMAT.format(date)
}

export function formatValue(value: unknown): string {
  if (typeof value === 'number') {
    return value.toLocaleString('fr-FR')
  }
  if (typeof value === 'boolean') {
    return value
      ? 'Oui'
      : 'Non'
  }
  if (typeof value === 'string') {
    return ISO_DATE.test(value)
      ? formatDate(value)
      : value
  }
  return JSON.stringify(value)
}
