# Scholarly Agent Skills Catalog (English)

Tool-agnostic AI Agent Skills and Rules applying software engineering discipline (DDD, TDD, Static Audit, Invariant Validation, Handoff) to academic research, literature review, and paper writing across all disciplines.

---

## 📋 Skill Catalog

| Skill | Engineering Concept | Description |
|---|---|---|
| [`paper-writing-onboarding`](paper-writing-onboarding/SKILL.md) | Onboarding / Tutorial | Guide first-time paper writers through setup and the phase-based writing workflow |
| [`research-plan-workshop`](research-plan-workshop/SKILL.md) | Requirements Elicitation / Inception | Lock the research question, audience/venue, and definition of done into a one-page plan through dialogue |
| [`primary-data-integration`](primary-data-integration/SKILL.md) | Data Fixtures / DB Seed | Structure, catalog, and integrate primary empirical data into thesis claims and evidence statements |
| [`scholarly-concept-modeling`](scholarly-concept-modeling/SKILL.md) | DDD (Ubiquitous Language) | Define polysemic & domain concepts with bounded contexts to prevent term ambiguity |
| [`counter-argument-tdd`](counter-argument-tdd/SKILL.md) | TDD (Red-Green-Refactor) | Draft potential counter-arguments (Red) before writing paragraphs (Green) to ensure robust argumentation |
| [`claim-evidence-gate`](claim-evidence-gate/SKILL.md) | Invariants / Preconditions | Audit claims against primary sources, empirical data, and citations |
| [`literature-gap-analysis`](literature-gap-analysis/SKILL.md) | Spec Gap Analysis | Compare existing literature (AS-IS) with paper novelty (TO-BE) for Introduction sections |
| [`pdf-paper-ingestion`](pdf-paper-ingestion/SKILL.md) | File Parser / Asset Extraction | Convert PDF papers to Markdown and extract embedded figures/images natively without external tools |
| [`academic-paper-translation`](academic-paper-translation/SKILL.md) | Globalization / i18n | Translate foreign papers into user's native language with parallel text and bilingual glossaries |
| [`literature-search`](literature-search/SKILL.md) | External API / Multi-Provider | Search papers across OpenAlex, arXiv, Crossref, and Semantic Scholar via JSON configuration |
| [`author-publication-versions`](author-publication-versions/SKILL.md) | Release Ledger / Version Pinning | Fetch Zenodo version lineages for the author's own works and record a cross-repository current-DOI ledger |
| [`diachronic-claim-typing`](diachronic-claim-typing/SKILL.md) | Type System / Stratigraphy | Type diachronic claims and audit period-section selection, transmission, continuity, and novelty over-claims |
| [`source-criticism-gate`](source-criticism-gate/SKILL.md) | Input Validation / Sanity Gate | Audit source trustworthiness (Tier 1-3) and block unverified websites, blogs, or social media |
| [`citation-traceability-audit`](citation-traceability-audit/SKILL.md) | Traceability / Static Analysis | Audit 1-to-1 matching between body text claims, footnotes, and bibliography references |
| [`session-research-handoff`](session-research-handoff/SKILL.md) | Session Handoff | Maintain research context, pending literature checks, and unproven claims across long sessions |
| [`pre-reading-briefing`](pre-reading-briefing/SKILL.md) | Reading Scaffold / Walkthrough | Present per-section prerequisites, claims, and anticipated objections before read-through, lowering review-phase comprehension cost |
| [`pre-submission-triage`](pre-submission-triage/SKILL.md) | Triage / Release Gate | Classify pre-submission gate WARN/FAIL findings into must-fix / needs-review / acceptable with recorded rationale |
| [`reviewer-readability-check`](reviewer-readability-check/SKILL.md) | Readability Gate / Lint | Detect internal codes, timestamps, and version leaks in prose, and classify whether the text is at reviewer-readable vocabulary level |
| [`terminology-consistency`](terminology-consistency/SKILL.md) | Terminology Lint / Ubiquitous Language | Mechanically detect terminology drift and unglossed English, discover semantic drift via LLM review, and accumulate findings in variants.yml |
| [`sensitive-expression-guard`](sensitive-expression-guard/SKILL.md) | Sensitivity Gate / Adversarial Reader | Screen absolute quantifiers, deficit-model vocabulary, author-misidentification co-occurrence, and abstract register policy; simulate a careless adversarial reader and accumulate decisions in sensitive-expressions.yml (critical for self-referential DSR) |
| [`submission-venue-advisor`](submission-venue-advisor/SKILL.md) | Deployment / Release | Recommend a venue and draft field-level deposit metadata for the publication form |
| [`design-science-research`](design-science-research/SKILL.md) | DSR / Process Evidence | Support DSR paper structuring, existence proof vs causal claim distinction, and process evidence management |
| [`friction-driven-skill-improvement`](friction-driven-skill-improvement/SKILL.md) | Telemetry / Retrospective | Capture friction signals during writing sessions as one-line logs and draft skill improvement proposals at session end |
| [`prose-style-guide`](prose-style-guide/SKILL.md) | Style Guide / Writing Rules | Before and during chapter writing, autonomously maintain a readable academic style for reviewers and general readers |

---

## 🔗 Skill Relationships

> Solid arrows indicate primary data-flow dependencies (output → input). Dashed arrows indicate cross-cutting skills that can be invoked at any stage.

```mermaid
graph TD
    K[paper-writing-onboarding] -.->|before writing begins| RP
    RP[research-plan-workshop] --> A
    RP --> F
    RP -.->|if diachronic| DCT[diachronic-claim-typing]
    DCT --> A
    A[literature-search] --> SC[source-criticism-gate]
    APV[author-publication-versions] -.->|lock own-work DOI| A
    APV -.->|current DOI for related ids| L
    SC --> B[pdf-paper-ingestion]
    B --> C[academic-paper-translation]
    SC --> E[literature-gap-analysis]
    C --> E
    D[primary-data-integration] --> E
    E --> G[counter-argument-tdd]
    G --> H[claim-evidence-gate]
    H --> I[citation-traceability-audit]
    I --> RR[reviewer-readability-check]
    RR --> TC[terminology-consistency]
    TC --> SE[sensitive-expression-guard]
    SE --> PT[pre-submission-triage]
    PT --> L[submission-venue-advisor]
    G --> PS[prose-style-guide]
    PS -.->|before and during writing| G

    F[scholarly-concept-modeling] -.->|any stage| G
    F -.->|any stage| H
    DCT -.->|check T3–T5| H
    J[session-research-handoff] -.->|end of session| A
    J -.->|end of session| I
    PR[pre-reading-briefing] -.->|before read-through| H
    PR -.->|before read-through| I
    FD[friction-driven-skill-improvement] -.->|during and at end of session| J

    classDef default fill:#eceff1,stroke:#546e7a,color:#212121
    style K fill:#c8e6c9,stroke:#2e7d32,color:#1b5e20
    style RP fill:#ffe0b2,stroke:#ef6c00,color:#e65100
    style F fill:#e1bee7,stroke:#6a1b9a,color:#4a148c
    style DCT fill:#e1bee7,stroke:#6a1b9a,color:#4a148c
    style J fill:#fff9c4,stroke:#f9a825,color:#212121
    style PR fill:#fff9c4,stroke:#f9a825,color:#212121
    style FD fill:#fff9c4,stroke:#f9a825,color:#212121
    style PS fill:#fff9c4,stroke:#f9a825,color:#212121
    style PT fill:#ffcdd2,stroke:#c62828,color:#b71c1c
    style RR fill:#ffcdd2,stroke:#c62828,color:#b71c1c
    style TC fill:#ffcdd2,stroke:#c62828,color:#b71c1c
    style SE fill:#ffcdd2,stroke:#c62828,color:#b71c1c
    style L fill:#bbdefb,stroke:#1565c0,color:#0d47a1
```

**Legend**:
- 🟢 `paper-writing-onboarding` — Entry-point skill (invoked at project start or by first-time writers)
- 🟠 `research-plan-workshop` — Phase 0 interactive planning skill (invoked when the research question is unsettled)
- 🟣 `scholarly-concept-modeling` — Cross-cutting concept definition skill (invoked when outlining or introducing new concepts)
- 🟣 `diachronic-claim-typing` — Diachronic claim typing (invoked before literature search and before cross-period sentences in conceptual history / genealogy)
- 🟡 `session-research-handoff` — Cross-cutting session continuity skill (invoked at session end or context limit approach)
- 🟡 `pre-reading-briefing` — Review-phase reading support skill (invoked before draft read-through or sharing with reviewers)
- 🟡 `friction-driven-skill-improvement` — Cross-cutting friction observation and improvement proposal skill (invoked on friction detection and at session end)
- 🟡 `prose-style-guide` — Cross-cutting writing style skill (invoked before and during chapter writing)
- 🔴 `pre-submission-triage` — Pre-submission gate judgment skill (invoked when the gate runs before manuscript build / submission)
- 🔴 `reviewer-readability-check` — Reviewer-readability gate skill (mandatory on chapter completion and manuscript build)
- 🔴 `terminology-consistency` — Terminology consistency gate skill (mechanical layer mandatory on chapter completion and build; semantic drift discovered via LLM review and accumulated)
- 🔴 `sensitive-expression-guard` — Sensitive-expression gate skill (mechanical layer mandatory on chapter completion and build; banned regressions are FAIL; adversarial-reader review and yml accumulation)
- 🔵 `submission-venue-advisor` — Terminal publication skill (invoked after all quality gates pass; drafts deposit metadata per field)
- ⚪ `author-publication-versions` — Own-work Zenodo version ledger (invoked when locking cite / related-identifier DOIs)

