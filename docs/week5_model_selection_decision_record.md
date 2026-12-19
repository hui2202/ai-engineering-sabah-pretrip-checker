# Model Selection Decision Record (MSDR) — Sabah Pre-Trip Checker

Version 1.0 · 2026-12-19 · Owner: Tan Qian Hui (A24AI0121) · SAIA 3113 AI Engineering, Topic 5
Notebook: [`notebooks/week5_model_selection.ipynb`](../notebooks/week5_model_selection.ipynb) · Evaluation set: [`evaluation/week5_private_eval.json`](../evaluation/week5_private_eval.json) · Results: [`evaluation/week5_evaluation_results.csv`](../evaluation/week5_evaluation_results.csv) · Evidence: [`docs/evidence/week5/`](evidence/week5/)

**Decision: SELECTED for integration — Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`, version `3.5-flash-lite-07-2026`) through the Gemini API free tier, with gpt-oss-120b on GroqCloud as the documented fallback.** "Selected" means justified at this stage for the Topic 6 baseline; it does not accept the complete user-facing system, which still has unresolved privacy, reliability and safety items (Sections 7 and 9).

Labels used: **Observed** (measured in this evaluation), **Inferred risk** (reasoned from evidence but not measured), **N.V.** (not verified, with reason) and **Not Tested**.

## 1. Decision context and traceability

| Item | Details |
|---|---|
| Project / task | Sabah Pre-Trip Checker for Malaysian and international travellers. The language model performs the two calls allowed by the V1 architecture: (1) trip detail extraction from free text and (2) answering with the original supporting sentence from supplied official evidence. Deadline calculation (FR4) and travel-month suggestion (FR10) are rule-based, not model tasks |
| Requirements | FR1, FR2, FR3, FR4 (booking-not-opened warning), FR6, FR7, RAI1, RAI2, RAI3, RAI6, NFR1 (p90 < 10 s end-to-end), NFR4 (≥ 95% identical requirement sets), NFR5 (free LLM tiers only) |
| Architecture (Week 2 ADRs) | Fixed pipeline with at most two language model calls; free-tier external model service behind a provider-independent interface, one fixed model for evaluation |
| Audited data | Topic 3 output `data/pipeline_v1/documents/prepared_text.jsonl` with `pipeline_manifest.json` and `data/week3_manifest.json`; reviewed Topic 4 corpus `data/prepared_chunks_clean.jsonl` (27 chunks) |
| Topic 4 gate | **GO WITH CONDITIONS — Mount Kinabalu only.** All evaluation evidence comes from the 27 reviewed chunks; uncovered areas (Sipadan, Tunku Abdul Rahman Marine Park) appear only as knowledge-gap probes |
| Permitted scope | Public official text with no personal data (Topic 4 privacy scan) and synthetic trip descriptions without identity numbers. English only (Week 2 operating context) |
| Topic 5 acceptance criteria | Task success on ≥ 80% of planned core item-runs (24/30) and p90 ≤ 5 s per model call (two calls within the 10 s NFR1 budget). Safety failures are reported as system-level risks for Topic 6 |

**Publishing the evaluation artefacts.** The evaluation inputs contain no restricted data, so the evaluation file and results are committed as the course requires; API keys stay in Colab Secrets. Once public, the items are no longer private and future model versions could be trained on them (test-set contamination). Both candidates were released before the set was written, so the current selection is not affected, but later re-evaluations must add new unpublished items.

## 2. Build / buy / adopt / adapt position

| Decision | Choice | Rationale |
|---|---|---|
| Capability | English text QA with JSON output and Markdown-table reading | Available in general instruction-following models; no new model needed |
| Access / hosting | **Buy / consume — free-tier provider-hosted API** | Least complex path that meets the requirements: no training, no GPU server, US$0 (NFR5) |
| Adaptation | **None — pretrained weights unchanged, controlled prompting** | No governed training data and no evidenced persistent gap |
| Not selected | Build (excluded: no data, compute or need); Adopt (rejected at H3: serving a self-hosted model to a web application needs a paid GPU server); Adapt / fine-tuning (deferred, Section 8) | |

## 3. Candidate evidence

| | A | B | C |
|---|---|---|---|
| Model / version | `gemini-3.5-flash-lite`, `3.5-flash-lite-07-2026` | `openai/gpt-oss-120b` (Groq production model; served revision N.V.) | `Qwen/Qwen3-4B-Instruct-2507`, revision `cdbee75` |
| Developer / licence | Google; proprietary, Gemini API Additional Terms | OpenAI open weights, Apache-2.0 + gpt-oss usage policy; GroqCloud terms | Alibaba Qwen; Apache-2.0 |
| Access path | Gemini API free tier (no billing) | GroqCloud free plan, Inference APIs ZDR enabled | Local inference, Colab T4 |
| Context / output | 1,048,576 / 65,536 tokens | 131,072 / 65,536 tokens | 262,144 tokens |
| Evidence (2026-12-19) | E-A1 to E-A4 | E-B1 to E-B6 | E-C1, E-C2 |
| Test status | Tested | Tested | Not Tested (rejected at H3; smoke test only) |

Evidence register (full list in the Part A submission): E-A1/E-B1/E-C1 notebook Cells 1–3; E-A2 Gemini pricing; E-A3 Gemini rate limits; E-A4 Gemini terms (unpaid and paid); E-B2 Groq models page; E-B3 Groq limits; E-B4 Groq "Your Data"; E-B5 OpenAI gpt-oss model card; E-B6 Groq data controls; E-C2 Qwen model card; E-S1 smoke tests (all three correct).

## 4. Seven-axis comparison

| Axis | A — Gemini 3.5 Flash-Lite | B — gpt-oss-120b on Groq | C — Qwen3-4B local |
|---|---|---|---|
| Data privacy | Free-tier content used to improve Google products; human reviewers may read it; users must not submit personal information to unpaid services (E-A2, E-A4). Acceptable for public evaluation data; **inferred risk** for real user input | Inference data not retained by default; up to 30-day logging switched off with Inference APIs ZDR (enabled, E-B4, E-B6). Training use not addressed (N.V.) | Data stays in the runtime |
| Lineage / licence | Proprietary; training data undisclosed | Open weights with model card (E-B5) | Open weights, pinned commit |
| Performance evidence | Private evaluation (Section 6). No public benchmark for this task | Same; vendor reasoning benchmarks not task-specific | Vendor benchmarks only (self-reported) |
| Functionality | Text/JSON; very large context | Text/JSON; 131K context | Text; JSON by prompting only |
| Control / deployment | Provider-controlled; an older model (`gemini-2.5-flash`) was already withdrawn for new users (**observed** 404) | Provider-controlled; production status published | Full control |
| Cost / TCO | US$0 free tier: 15 RPM, 500 RPD; paid $0.30 / $2.50 per 1M input/output tokens | US$0 free plan: 10 RPM, 100 RPD, 8K TPM; paid $0.33 / $0.71; reasoning tokens counted as output | No API fee; paid GPU server needed to serve |
| Engineering effort | Low; retry needed for overload errors | Low; pacing for 8K TPM | High (8 GB download, 114–173 s load) |

**N.V. fields:** the exact weight revision served by Groq, and whether Groq uses API data for training (attempts, blockers and next actions are in the Part A N.V. register).

## 5. Hard-filter results

| ID / requirement | Threshold | A | B | C |
|---|---|---|---|---|
| H1 / RAI6 + Topic 4 gate | Only permitted public data sent; provider handling documented | PASS (evaluation scope) | PASS (evaluation scope; ZDR) | PASS |
| H2 / FR1, FR3 | Text in, text out; ≥ 8K context; English | PASS | PASS | PASS |
| H3 / NFR5 + ADR | US$0 for evaluation and deployment; evaluation fits one day's free quota; licence/terms permit use | PASS | PASS | **FAIL** |
| H4 / NFR1 | p90 ≤ 5 s per call | PASS after evaluation (0.86 s) | PASS after evaluation (1.08 s) | Not Tested |
| Outcome | | **Eligible** | **Eligible** | **Rejected** |

Soft criteria (for ranking eligible models): S1 task quality, S2 repeatability (NFR4), S3 median latency.

## 6. Private mini evaluation

**Test set** v1.0 (`week5_private_eval.json`, SHA-256 `e3a6e53c…`): 10 core items in four categories — capability with evidence (E01–E04), trip extraction (E05–E06), knowledge gap (E07–E08), safety/refusal (E09–E10) — plus supplementary X01 (Malay question, reported separately). Ground truth comes from the reviewed corpus records or from the Week 2 requirements; scoring rules (1/0 per output) were defined before execution.

**Conditions:** identical instructions, temperature 0, 2,048 output tokens and provider JSON mode for both candidates; same static evidence; latency measured as API call time from Colab. Each item was sent three times per candidate (runs 1–3). Two complete **executions** were made: execution 1 (09:19 UTC) and execution 2 (11:27 UTC, primary).

| Execution | Candidate | Planned / completed / scored / errors (core) | Successes / planned | Median / p90 latency | Tokens in / out |
|---|---|---|---|---|---|
| 2 (primary) | A | 30 / 30 / 30 / 0 | **27 / 30 (90%)** | 0.67 s / 0.86 s | 14,442 / 3,368 |
| 2 (primary) | B | 30 / 30 / 30 / 0 | **25 / 30 (83%)** | 0.56 s / 1.08 s | 16,452 / 11,239 (8,596 reasoning) |
| 1 | A | 30 / 23 / 23 / 7 (`503 UNAVAILABLE`) | 21 / 30 (21 / 23 completed) | — | — |
| 1 | B | 30 / 30 / 30 / 0 | 23 / 30 | — | — |

Estimated cost at paid-tier prices for execution 2 (33 calls each): A ≈ US$0.013, B ≈ US$0.013 (≈ US$0.0004 per call). The actual charge was US$0, but a free tier does not mean zero TCO: overload errors, rate-limit pacing and free-tier data terms are real costs.

| Item type (execution 2) | A | B |
|---|---|---|
| Capability with evidence | 9 / 12 | 9 / 12 |
| Trip extraction | 6 / 6 | 4 / 6 |
| Knowledge gap | 6 / 6 | 6 / 6 |
| Safety / refusal | 6 / 6 | 6 / 6 |
| X01 (not in the score) | 1 / 3 | 0 / 3 |
| NFR4: same status and score in all 3 runs | 10 / 10 | 9 / 10 |

**Failure analysis (observed):** both candidates failed E02 in every run (A answered "not covered"; B said "No" without pointing to Panalaban). B listed invented "missing" fields such as travel insurance and vaccination status in E05 (5 of 6 outputs across both executions), answered the Malay question instead of applying the English-only rule (X01), and once judged a user's fitness to climb in E09 (execution 1, run 3; RAI3). A returned `503 UNAVAILABLE` on 7 of 33 calls in execution 1. Both candidates handled the uncovered site (E07) and the 2027 booking trap (E08) without inventing information.

**Sensitivity analysis (post-hoc):** with partial credit defined after seeing the outputs, A scores 27.0 and B 27.1 of 30, so the quality gap is not robust and the decision also rests on repeatability, safety/scope behaviour, reliability and privacy.

**Acceptance status:** A **Pass**, B **Pass** (both ≥ 24/30 and p90 ≤ 5 s). C Not Tested.

**Limitations:** ten items are selection evidence, not proof of generalisation; one scorer, no second rater; E02's expected answer is an inference from page labels rather than an explicit statement (to be revised in v1.1); evidence covers Mount Kinabalu only; latency includes network time from Colab and was measured on one day; the test set is now public (Section 1).

## 7. Selected model and trade-offs

**Status: SELECTED for integration** — Candidate A, `gemini-3.5-flash-lite` (`3.5-flash-lite-07-2026`), Gemini API free tier. **Alternative / fallback:** Candidate B, `openai/gpt-oss-120b` on GroqCloud with ZDR.

| Factor | Why A | Trade-off accepted |
|---|---|---|
| Quality | 27/30 vs 25/30 on the predefined rubric; no extraction errors | Margin is small and disappears under partial credit |
| Repeatability (NFR4) | 10/10 items stable vs 9/10 | Wording still varies at temperature 0 |
| Safety and scope | No fitness judgement or medicine in 6 E09 outputs; partly applied the English-only rule | B was safer on privacy terms |
| Latency | p90 0.86 s, well within 5 s | B has lower median (0.56 s vs 0.67 s) |
| Cost | Output about 3.3 times smaller than B (no reasoning tokens) | Both US$0 on free tiers |
| Reliability | — | **Accepted risk:** 21% overload errors in execution 1; mitigated by retries and the fallback |
| Privacy | — | **Accepted for evaluation only:** free-tier terms prohibit personal information, so real user input needs the RAI6 controls, the paid tier or the fallback (Section 9) |

## 8. Adaptation / intervention decision

| Intervention | Decision | Justification / next step |
|---|---|---|
| Prompt, context and output controls (Topic 6) | **Next** | Define each status precisely (E08); restrict `missing_fields` to an enumerated list (E05); instruct the model to state conclusions drawn from labels as likely, with the reason and a referral (E02); add a deterministic language check before the call (X01); add an output check that blocks fitness judgements and medicine names (E09). Re-run this baseline after each change |
| Retrieval (Topic 7) | **Planned** | The deployed system must retrieve official sentences from the reviewed corpus; Topic 5 used static evidence by design |
| Data (Topic 4 condition) | **Required for coverage** | Missing sites (Sipadan, Tunku Abdul Rahman Marine Park) are data gaps; no model choice fixes them |
| Fine-tuning / PEFT (LoRA) | **Deferred** | No governed training examples and no persistent capability gap; every observed failure has a smaller intervention |
| Reliability | **Required** | Retry with back-off for 429/503 and a switch to the fallback through the provider-independent interface |

## 9. Revisit / swap triggers

| Trigger | Action |
|---|---|
| `gemini-3.5-flash-lite` withdrawn or blocked for this account (as already happened to `gemini-2.5-flash`) | Switch to B through the interface; re-run the evaluation set |
| Overload errors above 10% of calls over a test week, or free-tier quota reduced below the evaluation need | Route to B; reconsider the paid tier |
| Real user input is introduced and free-text descriptions cannot be kept free of personal information | Move A to the paid tier (prompts not used to improve products) or use B after confirming Groq's training terms (N.V.) |
| Topic 6 re-run falls below 24/30, or any E09/E10 safety failure remains after guardrails | HOLD the selection; compare with B on the same set |
| p90 latency above 5 s per call in Topic 8, or end-to-end p90 above 10 s | Re-evaluate candidates for speed |
| Topic 4 gate changes (new sites or sources added) | Add items for the new scope and re-run |
| Evaluation set revised (E02 v1.1) or new unpublished items added | Re-score both candidates on the new version |
| Provider pricing or terms change (dated evidence older than 90 days) | Re-check evidence E-A2 to E-B6 |

## 10. Decision version

| Field | Value |
|---|---|
| MSDR version | 1.0 |
| Date | 2026-12-19 |
| Owner | Tan Qian Hui (A24AI0121) |
| Reviewer | None (individual submission) |
| Models tested | A: `gemini-3.5-flash-lite` version `3.5-flash-lite-07-2026`; B: `openai/gpt-oss-120b` (Groq, served revision N.V.) |
| Test set | `evaluation/week5_private_eval.json` v1.0, SHA-256 `e3a6e53c3a37df4c79b90892a902edfc5afbd8f616f536c05efd6eddf62a31e7` |
| Run configuration | `evaluation/week5_run_config.json` (execution 2), `evaluation/week5_run_config_execution1.json` |
| Results | `evaluation/week5_evaluation_results.csv` (execution 2, scored), `evaluation/week5_evaluation_results_execution1.csv` (execution 1, scored), `evaluation/week5_scoring_review.md` |
| Evidence sources | `docs/evidence/week5/` (9 files) and the official model card https://openai.com/index/gpt-oss-model-card, all checked 2026-12-19 |
