export function chemToLatex(text) {
  if (!text) return ''

  let result = text
    .replace(/->/g, ' \\rightarrow ')
    .replace(/<->/g, ' \\rightleftharpoons ')

  result = result.replace(/([A-Z][a-z]?)(\d+)/g, '$1_{$2}')

  result = result.replace(/(\d+)([+-])/g, '^{$1$2}')
  result = result.replace(/([A-Za-z\}])([+-])(?!\d)/g, '$1^{$2}')

  result = result.replace(/\(([glsaq]+)\)/g, '\\text{($1)}')

  return result
}

export function formatCoefficient(coeff, formula) {
  const latex = chemToLatex(formula)
  if (coeff === 1) return latex
  return `${coeff}${latex}`
}

export function formatBalancedEquation(species, coefficients, numReactants) {
  const left = []
  const right = []

  for (let i = 0; i < species.length; i++) {
    const formatted = formatCoefficient(coefficients[i], species[i])
    if (i < numReactants) {
      left.push(formatted)
    } else {
      right.push(formatted)
    }
  }

  return left.join(' + ') + ' \\rightarrow ' + right.join(' + ')
}
