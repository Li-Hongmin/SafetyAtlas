# Claim Boundaries and Risks

## Boundary 1: Label Change Is Not Toxicity Truth

FDA safety-related labeling changes are regulatory safety knowledge updates. They are influenced by
evidence accumulation, regulatory action, sponsor behavior, clinical use, and time. The project
predicts future label updates, not all real toxicity.

## Boundary 2: FAERS Is Weak Evidence

Spontaneous report data can contain duplicates, incomplete information, reporting bias, and
unverified medical information. Disproportionality signals are associations, not causal estimates and
not incidence.

Default wording:

```text
weak pharmacovigilance signal
```

Avoid:

```text
FAERS-proven adverse reaction
```

## Boundary 3: Human Genetics Is Mechanism Support

Target genetic associations can support biological plausibility and on-target liability, but they do
not prove that a specific drug will produce a specific adverse event.

## Boundary 4: Healthy Cell Atlases Are Baseline Exposure Maps

Human cell atlases usually represent normal or reference tissue contexts. They may miss disease-state
expression, dose response, metabolite effects, immune idiosyncrasy, and exposure pharmacokinetics.

## Boundary 5: Label-Derived Proxies Are Sensitivity Inputs

Important bias and context factors:

- Therapeutic indication.
- ATC class.
- Drug age.
- Market exposure.
- Historical label length.
- Prior label-change frequency.
- Class-wide regulatory attention.

The current pilot only implements partial openFDA-label-derived proxies for several of these
factors. Therapeutic class comes from openFDA pharmacologic-class fields when present,
indication is a broad keyword proxy, drug age is a label/SrLC-observation proxy, and label length is
a current-label text-size proxy. These reduce an important artifact gap but do not establish
adequate bias control.
Proxy-adjusted model variants should be described as label-derived proxy sensitivity analyses. They do not replace
within-class comparisons, indication-matched negative controls, exposure adjustment, or independent
external validation.

Required analyses:

- Within-class comparison.
- Indication-matched negative controls.
- Drug age and label-history covariates.
- Label-history-only baseline.

## Boundary 6: Prospective Watchlists Are Research Hypotheses

Any future watchlist must be described as:

```text
research-prioritized hypotheses for pharmacovigilance review
```

Do not describe watchlist entries as clinical recommendations, regulatory conclusions, or confirmed
risks.
