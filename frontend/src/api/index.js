import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export function balanceEquation(equation) {
  return api.post('/balance', { equation })
}

export function calculateThermo(equation, method, temperature, bondsBroken, bondsFormed) {
  const payload = { equation, method, temperature }
  if (bondsBroken) payload.bonds_broken = bondsBroken
  if (bondsFormed) payload.bonds_formed = bondsFormed
  return api.post('/thermodynamics', payload)
}

export function calculateEquilibrium(equation, initialConcentrations, kc, temperature) {
  return api.post('/equilibrium', {
    equation,
    initial_concentrations: initialConcentrations,
    kc,
    temperature,
  })
}
