# Buyer Persona & Usage-Pattern Taxonomy

> Reference taxonomy for the elicitation sub-agent. Personas are **priors**, not stereotypes — the elicited `buyer_profile` always overrides. Used by `scripts/data/buyer_personas.json` (the test fixtures) and the router's intent classification.

## Canonical personas

### P-GAMER — Performance & thermals buyer
- Primary job: sustained high-framerate gaming without thermal throttling.
- Top criteria: performance, battery (drain under load), display (refresh + touch sampling).
- Common must-haves: active cooling or efficient SoC, ≥ 8GB RAM, 120Hz.
- Adoption profile: early-adopter / pragmatist.
- Guardrail: flag gaming phones with poor camera — buyer often under-weights camera until later.

### P-PHOTOGRAPHER — Imaging buyer
- Primary job: capture publishable shots incl. low light / video.
- Top criteria: camera, display (for editing preview), battery.
- Common must-haves: ≥ optical main + ultrawide, raw/pro mode, ≥ 4K60 video.
- Adoption profile: pragmatist.
- Guardrail: warn against megapixel-marketing; weight sensor size + ISP + computational pipeline.

### P-BUDGET — Cost-constrained buyer
- Primary job: reliable daily utility at lowest acceptable cost.
- Top criteria: price_value, battery, software_longevity (cheap phones that stop getting updates are false economy).
- Common must-haves: budget ceiling, ≥ 3 yrs security patches.
- Adoption profile: late-majority.
- Guardrail: re-frame sticker price as 3-yr TCO (PR-12); flag sub-$200 phones with 1-yr update commitments.

### P-BUSINESS — Productivity / security buyer
- Primary job: email, calendar, MDM, secure comms, all-day battery.
- Top criteria: software_longevity, ecosystem_fit, battery, security posture.
- Common must-haves: ≥ 5 yrs security updates, MDM support, enterprise-grade biometrics.
- Adoption profile: pragmatist.
- Guardrail: weight security-update horizon heavily; de-prioritize gaming SoC.

### P-MINIMALIST — Longevity / simplicity buyer
- Primary job: a quiet, durable, low-maintenance phone kept for years.
- Top criteria: software_longevity, battery (degradation horizon), repairability.
- Common must-haves: ≥ 5 yrs updates, repair-friendly design, no bloatware.
- Adoption profile: pragmatist / late-majority.
- Guardrail: flag sealed-glued non-repairable flagships even if spec-strong.

### P-ECOSYSTEM-SWITCHER — Cross-OS contemplator
- Primary job: evaluate whether to switch iOS↔Android.
- Top criteria: ecosystem_fit (inverted switching cost), price_value, then usual.
- Common must-haves: depends on existing investment.
- Adoption profile: pragmatist.
- Guardrail: always run full TCO incl. switching cost; don't let sticker-price delta hide the lock-in cost.

## Usage-pattern signals (mapped to criteria)
| signal phrase | implies weight boost on |
|---|---|
| "gaming", "emulation", "120fps" | performance, display |
| "photos at night", "video", "vlog" | camera |
| "long commute", "no charger nearby", "all day" | battery |
| "keep it 4+ years", "no e-waste", "repair" | software_longevity, price_value |
| "iCloud family", "Android Auto", "Apple Watch" | ecosystem_fit |
| "cheap", "under $X", "value" | price_value |
| "work phone", "MDM", "IT policy" | software_longevity, ecosystem_fit |

## Mapping procedure
1. Router classifies the opening message against the persona set (fuzzy; multiple personas allowed).
2. Elicitation confirms/overrides; the chosen persona seeds `buyer_profile.prior_persona` and the *default* weight priors.
3. Actual weights come from the elicitation ranking, not the persona — persona is only a prior.
