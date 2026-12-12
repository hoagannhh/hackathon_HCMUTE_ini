export function blockedChecks(request, attempt) {
  return (request?.events || []).filter((event) =>
    event.decision === 'BLOCK' &&
    event.gate.startsWith('GATE_') &&
    (attempt == null || event.attempt === attempt),
  )
}
