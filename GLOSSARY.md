# QuoteTrace terms · schema 1

- **Evidence** contains all candidates by field. Each carries its raw text, parsed value or null, excerpt, one-based page and optional fractional page box ordered as left, top, width, height.
- **Observed total** is one unambiguous printed amount and its source. A malformed or conflicting candidate makes this null. The evidence list remains available.
- **Computed total** is the exact sum of the parsed subtotal and tax when that rule applies. It can exist without a printed total.
- **Accepted total** is `fields.total`. A missing, ambiguous, unsupported or mismatching amount is withheld as JSON null. Money values use decimal strings with two fractional digits.
- **Flag** requests a human check. A payment flag is independent of the arithmetic result.
- **Suggestion** is a provider-selected category and exact page citation with a fixed next step. Matching text establishes provenance only. A reviewer must check that the excerpt supports the concern.
- **Verified record** comes from an independent channel. Neither a statement in the PDF nor a model response can supply it.
