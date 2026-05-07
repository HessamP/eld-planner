const rawApiBase = 'https://api.hessamp.com/api'
const apiUrl = new URL(rawApiBase)

apiUrl.port = ''

export const API_BASE = apiUrl.toString().replace(/\/$/, '')
