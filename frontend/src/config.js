const rawApiBase = 'http://185.231.59.74:8000/api'
const apiUrl = new URL(rawApiBase)

apiUrl.port = ''

export const API_BASE = apiUrl.toString().replace(/\/$/, '')
