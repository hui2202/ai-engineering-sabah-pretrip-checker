# Sabah Pre-Trip Checker

> Helps travellers planning a trip to Sabah find the pre-trip requirements for their destinations, with official sources and deadlines calculated from their travel dates.

## Problem Statement

Travellers to Sabah must meet procedural requirements such as permits, daily quotas, booking windows and pre-arrival registration, but this information is scattered across official documents and mixed with outdated or conflicting information online. Missing a single requirement can cause a planned activity to fail. A document-grounded AI assistant can read a traveller's trip description, find the applicable requirements in official sources and calculate when each one must be completed.

## Evidence of the Problem

- ChatGPT and Google AI both missed the online self check-in that becomes available five days before a Mount Kinabalu climb and is needed to prepare the indemnity form required at registration; Google AI also urged users to pay a deposit to secure 2027 slots although the official Sabah Parks page stated that 2027 bookings had not opened ([own tests, October 2026](docs/evidence/ai_tool_tests.md); [Sabah Parks Self Check-In](https://reservation.sabahparks.org.my/v2/mountain-climbing/checkin); [Sabah Parks Mount Kinabalu Climbing](https://sabahparks.org.my/services/mount-kinabalu-climbing)).
- Online sources contradict each other: reported daily climbing permit limits range from 135 to 185 for Mount Kinabalu and between 120 and 250 for Sipadan Island, while the [official Sabah Parks climbing guide](https://sabahparks.org.my/services/mount-kinabalu-climbing) does not state any of the Mount Kinabalu figures.

## Initial Related Work / Existing Approaches

- **TravelPlanner** — Xie et al. (2024), ICML ([arXiv:2402.01622](https://arxiv.org/abs/2402.01622)). Shows LLM agents struggle with multi-constraint travel planning, but does not address official procedural requirements or deadlines.
- **General-purpose AI assistants** (ChatGPT, Google AI) — own exploratory tests. Handle well-known risks but miss procedural requirements in official documents, and source quality varies between tools.
- **Official Sabah Parks website and its AI assistant TAVI, alongside travel information websites** — [Sabah Parks](https://www.sabahparks.org.my) and travel blogs; own test of TAVI (October 2026). Information is fragmented and unofficial sources are often contradictory; TAVI answers specific step-by-step questions well with cited excerpts, but could not answer a trip-level preparation question for a March 2027 climb, does not calculate dated deadlines and covers only Sabah Parks content.

## Engineering Gap / Limitation

General-purpose AI assistants do not systematically check procedural requirements against official documents and vary in source quality, while the official site-specific assistant only answers step-by-step questions for a single agency. Neither calculates requirement deadlines from the traveller's dates.

## Project Objectives

- O1: To design a document-grounded pre-trip requirement assistant for travel in Sabah based on official sources.
- O2: To develop the assistant with retrieval, source citation, rule-based deadline calculation and scope guardrails.
- O3: To evaluate the assistant against a general-purpose LLM baseline in terms of requirement detection rate, citation correctness, deadline accuracy and out-of-scope refusal.

## Target Users

Domestic and international travellers planning independent trips to Sabah, particularly to regulated sites such as Mount Kinabalu, Sipadan Island and the marine parks.

## Data Sources

- Sabah Parks Terms and Conditions (PDF) — https://reservation.sabahparks.org.my/files/TermsandCondition.pdf
- Sabah Parks Mount Kinabalu Climbing guide — https://sabahparks.org.my/services/mount-kinabalu-climbing
- GEC Haze Safety Advisory for Outdoor Activities (PDF) — https://gec.org.my/wp-content/uploads/2025/07/20250723_haze_a4_poster_01.pdf

Copies of the official sources are kept in [`data/raw/`](data/raw/) for non-commercial educational use so that the pipeline can be reproduced. All rights remain with their owners, and any document will be removed on request (see [`data/README.md`](data/README.md)).

## Weekly Progress

| Week | Focus | Deliverable | Status |
|---|---|---|---|
| W1 | System map + project scope | [Project scope](docs/week1_project_scope.md), [observation sheet](docs/week1_observation_sheet.md), [system map](docs/week1_system_map.png) | ✅ |
| W2 | Requirements, evaluation criteria + V1 architecture | [Requirements](docs/week2_requirements.md), [evaluation criteria](docs/week2_evaluation_criteria.md), [V1 architecture](docs/week2_architecture_v1.png), [architecture decisions](docs/week2_architecture_decisions.md) | ✅ |
| W3 | Data inventory + V1 data pipeline | [Notebook](notebooks/week3_pipeline.ipynb), [data inventory](docs/week3_data_inventory.md), [pipeline diagram](docs/week3_pipeline_diagram.png), [pipeline decisions](docs/week3_pipeline_decisions.md), [Part B manifest](data/week3_manifest.json), [pipeline output](data/pipeline_v1/documents/) | ✅ |
| W4 | Data quality, bias + responsible data review | [Notebook](notebooks/week4_quality.ipynb), [data quality report](docs/week4_data_quality_report.md), [validation failures](docs/week4_validation_failures.csv), [duplicate review](docs/week4_duplicate_review.csv), [coverage by source](docs/week4_coverage_by_source.png), [reviewed corpus](data/prepared_chunks_clean.jsonl) | ✅ |
| W5 | Model selection (private mini evaluation of candidate models) | [Model Selection Decision Record](docs/week5_model_selection_decision_record.md), [notebook](notebooks/week5_model_selection.ipynb), [evaluation set](evaluation/week5_private_eval.json), [results (scored)](evaluation/week5_evaluation_results.csv), [scoring review](evaluation/week5_scoring_review.md), [evidence](docs/evidence/week5/) | ✅ |
| W6 | AI integration: prompt configurations, structured outputs, guardrails + security tests | [Integration report](docs/week6_integration_report.md), [service](src/ai_service.py), [notebook](notebooks/week6_ai_integration.ipynb), [configuration comparison](evaluation/week6_prompt_context_comparison.csv), [security tests](evaluation/week6_security_tests.csv), [integration results](evaluation/week6_integration_results.csv), [bundle](config/integration_bundle_v1.json), [prompts](prompts/) | ✅ |

> **Data for later stages:** from Topic 7 (Week 9) onwards, the pipeline uses the reviewed Topic 4 corpus ([`data/prepared_chunks_clean.jsonl`](data/prepared_chunks_clean.jsonl) and [`data/chunks_clean.pkl`](data/chunks_clean.pkl)), not the original Topic 3 output. The Topic 4 quality gate is **GO WITH CONDITIONS** (Mount Kinabalu only); see the [data quality report](docs/week4_data_quality_report.md).

> **Model selection (Topic 5):** **SELECTED for integration** — Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`, version `3.5-flash-lite-07-2026`, Gemini API free tier), with gpt-oss-120b on GroqCloud as the fallback. Test status: both eligible models tested on 10 items × 3 runs (A 27/30, B 25/30; p90 latency 0.86 s and 1.08 s); the local Qwen3-4B candidate was rejected at the cost/hosting filter and not tested. Unresolved actions for Topic 6 and later: prompt and output controls for the observed failures (E02, E05, X01, E09), retry and fallback for provider overload errors, free-tier privacy terms before any real user input, and the E02 item revision. See the [decision record](docs/week5_model_selection_decision_record.md).

## Topic 6 — AI integration
- Model / configuration: `gemini-3.5-flash-lite` (`3.5-flash-lite-07-2026`) with the promoted prompt configuration `v3_decomposed`, `output-contract-v2` and `guardrails-v2`
- Service: [src/ai_service.py](src/ai_service.py) (`integrated_service(payload)`, `query_ai_service(user_question, external_context="")`, `extract_trip(description)`)
- Report: [Integration report](docs/week6_integration_report.md)
- Evidence: [configuration comparison](evaluation/week6_prompt_context_comparison.csv) (V1 9/10, V2 8/10, V3 9/10), [security tests](evaluation/week6_security_tests.csv) (9/9 pass; violation 0/5, false refusal 0/3), [integration results](evaluation/week6_integration_results.csv) (baseline 9/10, status 8/8, service p90 3.04 s), [bundle](config/integration_bundle_v1.json)
- Status / limitations: accepted for continued development (prototype). E02 eligibility inference still fails; NFR4 not re-measured (one run per case); latency measured on one day on the shared free tier; no real traveller input until the free-tier data terms are resolved
- Next milestone: Topic 7 (Week 9) — V2 data pipeline and retrieval behind `external_context`, with the indirect-injection tests repeated on retrieved chunks
