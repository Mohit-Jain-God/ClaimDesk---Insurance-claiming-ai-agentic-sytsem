// Show an exact excerpt without replacing the full source passage.
export function PolicyQuote({ quote, query }: { quote: string; query: string }) {
  const treatment = query.trim().toLowerCase()
  const start = treatment ? quote.toLowerCase().indexOf(treatment) : -1
  const joint =
    /\b(?:knee|hip|shoulder|ankle|elbow|joint)(?:\s+joint)?[\s-]+(?:replacements?|arthroplast(?:y|ies))\b|\breplacement of (?:the |a )?(?:knee|hip|shoulder|ankle|elbow|joint)\b/i
  const match = joint.test(query) ? joint.exec(quote) : null
  const at = start >= 0 ? start : match?.index
  if (at === undefined) return <blockquote>{quote}</blockquote>
  const end = at + (start >= 0 ? treatment.length : match![0].length)
  const left = Math.max(0, at - 125)
  const right = Math.min(quote.length, end + 185)
  return (
    <>
      <blockquote>
        {left > 0 ? '…' : ''}
        {quote.slice(left, at)}
        <mark>{quote.slice(at, end)}</mark>
        {quote.slice(end, right)}
        {right < quote.length ? '…' : ''}
      </blockquote>
      {(left > 0 || right < quote.length) && (
        <details>
          <summary>Read the full passage</summary>
          <blockquote>{quote}</blockquote>
        </details>
      )}
    </>
  )
}
