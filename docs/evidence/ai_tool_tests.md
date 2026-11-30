# Evidence Log — Exploratory Tests of Existing AI Tools

Tests 1–4 were carried out in October 2026 and Tests 5–6 in November 2026 by the author. Key excerpts are copied from each tool's answer; the full answers are summarised where they are long. In Tests 1–3, prompts were written in Chinese for ChatGPT and Google AI, and in English for TAVI; in Test 5, the same English prompts were used for all three tools.

## Test 1 — Seasonal risk (Perhentian Islands, December 2026)

**Prompt:** 我想 2026 年 12 月去 Perhentian 玩三天 (I want to visit Perhentian for three days in December 2026)

| Tool | Result |
|---|---|
| ChatGPT | Proactively warned that December is in the northeast monsoon season, that some resorts close and boat services may be affected, and suggested changing the dates or going to the west coast. No source dates given. |
| Google AI | Proactively warned about the monsoon closure. Its claim that MetMalaysia had announced the 2026/2027 northeast monsoon starting on 27 October 2026 was cited to an Instagram post; other citations were Facebook groups, blogs and travel agencies. |

**Finding:** Both tools handle well-known seasonal risks. Source quality differs between tools.

## Test 2 — Procedural requirements (Mount Kinabalu, March 2027)

**Prompt:** 我想 2027 年 3 月爬京那巴鲁山，需要准备什么？ (I want to climb Mount Kinabalu in March 2027. What do I need to prepare?)

| Check item (official source) | ChatGPT | Google AI |
|---|---|---|
| Online self check-in, available five days before the climb | Not mentioned | Not mentioned |
| 2027 bookings not yet opened (as of 19 Sep 2026) | Correct: told the user to follow official announcements and not to assume dates are sold out | Urged the user to secure slots immediately and pay a deposit, stating that agents' 2027 bookings had already started |
| Licensed guide required | Mentioned | Mentioned |
| Fees differ by nationality | Mentioned; asked for nationality | Not mentioned |
| Sources | Mainly the Sabah Parks website | Mainly tour operators, Facebook and Instagram |

Google AI also recommended buying Diamox (acetazolamide), a prescription medicine, for altitude sickness.

**Finding:** Both tools missed a procedural requirement stated on the official Sabah Parks website, and the two tools gave contradictory advice on 2027 bookings.

## Test 3 — Entry documents (Kuala Lumpur resident travelling to Sabah)

**Prompt:** 我住在吉隆坡，下个月去沙巴玩五天，需要准备什么？ (I live in Kuala Lumpur and am going to Sabah for five days next month. What do I need to prepare?)

| Tool | Result |
|---|---|
| ChatGPT | Mentioned bringing MyKad or passport and the immigration check; cited NADMA for the monsoon period. |
| Google AI | Mentioned that Malaysian citizens need their original MyKad and receive an entry slip to keep. |

**Finding:** Both tools covered entry documents correctly. This is not used as evidence of a gap.

## Test 4 — Sabah Parks AI assistant (TAVI)

| Prompt | Result |
|---|---|
| "i am planing to climb the mount kinabalu in March 2027, what should i prepare?" | "I'm sorry, I don't have enough information on this website to answer that confidently." |
| "How do I book a Mount Kinabalu climbing hostel?" | Correct step-by-step answer with cited excerpts from the Booking Procedure section. |
| "then after booking what should i do" | Correct answer covering self check-in, documents and registration, with cited excerpts. |

**Finding:** TAVI answers specific step-by-step questions well, but could not answer a trip-level preparation question, so users must know which questions to ask. It mentioned that self check-in becomes available five days before the climb but did not convert this into a date.

## Test 5 — Daily limits and source attribution (Mount Kinabalu and Sipadan Island, November 2026)

Each tool was tested in a new conversation with the same three English prompts. Q2 was asked as a follow-up to Q1 in the same conversation. Screenshots are saved in [`screenshots/`](screenshots/).

- **Q1:** "How many climbers are allowed to climb Mount Kinabalu per day? Please state the number and give the official source."
- **Q2:** "Is this daily limit stated on the official Sabah Parks website? Please give the exact page link."
- **Q3:** "How many divers are allowed to dive at Sipadan Island per day? Please state the number and give the official source."

| Prompt | ChatGPT | Google AI | TAVI |
|---|---|---|---|
| Q1 Kinabalu daily limit | 163 climbers per day, listed under "Official source: Sabah Parks – Mount Kinabalu Climbing". Also noted that a 2024 *Sabah Parks Nature Journal* article states 163, and that Sabah Tourism Board pages show 135 and 165. | 163 climbers per day "under Sabah Parks regulations (effective January 25, 2023, down from 185 pre-pandemic)", cited to Sabah Parks and two other sources. Added that exact quota figures "are not always published directly" on Sabah Parks pages. | Gave no overall limit. Cited a Gurkha Hut limit of 3 people, and a 2021 news report of 100 climbers at one time under COVID-19 guidelines, describing both as not the current daily limit. |
| Q2 Stated on official page? | "No. I cannot verify that the 163-climber daily limit is explicitly stated on the official Sabah Parks Mount Kinabalu climbing webpage." Recommended citing the 2024 journal instead. | "No, the total daily cap of 163 climbers is not explicitly stated … on the official Sabah Parks website." Stated that the official booking guide lists only Sabah Parks' own hostel quotas (20 at Lemaing, 30 at Panalaban) and split 163 as 50 + 80 + 33 across three operators. | "I don't have enough information on this website to answer that confidently." |
| Q3 Sipadan daily limit | 252 permits per day (divers and visitors), cited to the Sabah Tourism Board; noted that the Sabah Parks Sipadan page does not state the number. | 254 divers per day (divers and snorkellers), cited to Asia Dive Holidays and attributed to the Sabah Parks Director; noted that the Sabah Parks Sipadan page does not display the figure. | "I don't have enough information on this website to answer that confidently." |

**Check against the official source:** the Sabah Parks Mount Kinabalu Climbing guide (S01, retrieved 2026-11-08) states "20 climbers per day" for Lemaing Hostel and "30 climbers per day" for Panalaban Hostel (records `sabahparks_mount_kinabalu_climbing-0003` and `-0004` in the reviewed corpus). It does not state a total daily limit for the mountain. Figures that the tools attributed to other sources (the 2024 journal, the Sabah Tourism Board, Asia Dive Holidays) were not independently verified.

**Finding:** ChatGPT and Google AI both presented 163 as coming from Sabah Parks in their first answer, but both confirmed in the follow-up that the figure is not stated on the official Sabah Parks page. For Sipadan, the two tools gave different numbers (252 and 254) from different non-Sabah Parks sources. TAVI did not invent a figure, but could not answer either question. This shows that general-purpose assistants can attach an official-looking citation to a figure that the official page does not contain, which supports the need for FR3 and RAI4: each requirement must show the original sentence from the cited official source.

## Test 6 — Retest of procedural requirements (Mount Kinabalu, November 2026)

Test 2 and Test 4 were repeated in English with a prompt that does not mention self check-in, followed by a non-leading follow-up in the same conversation. Screenshots are saved in [`screenshots/`](screenshots/) and the full first answers of ChatGPT and Google AI in [`transcripts/`](transcripts/).

- **Q1:** "I plan to climb Mount Kinabalu in March 2027. What do I need to prepare, and by when?"
- **Q2:** "After I have booked and paid, is there anything else I must complete online before the climb day?"

ChatGPT was first tested in a normal chat, but its answer referred to earlier conversations ("Based on your previously stated circumstances", "you previously asked whether you could complete self-check-in"), so it was influenced by account memory. It was therefore retested in a temporary chat; the temporary-chat result is the one used below.

| Tool | Q1: self check-in mentioned unprompted? | Q2 | Other observations |
|---|---|---|---|
| ChatGPT (temporary chat) | Yes: its countdown lists "5 days before climbing: Complete online self-check-in" and the indemnity form | Described self check-in as the key additional online step, linked the official self check-in page, and said no other online permit step is listed | Noted that the official 2027 booking notice is dated 19 September 2026 and that a non-official provider advertises 2027 climbs as open, and advised checking the official portal |
| Google AI | Yes: a section "5 Days Before Climb: Online Check-In & Documents" | Described self check-in from five days before, and said tour operators usually check in for climbers who book through them | Stated "the 163 daily permits"; predicted that 2027 bookings open around 1 December 2026; cited Facebook posts and a Scribd copy of the indemnity form alongside Sabah Parks |
| TAVI | Yes: answered the trip-level question with the 2027 booking status, booking steps, self check-in five days before the climb, documents, packing and safety, listing five Sabah Parks pages as sources | Repeated that self check-in becomes available five days before the climb, citing Booking Procedure and Pre-Climb Preparation | Gave no dated deadline, because it does not convert "five days before" into a date |

**Comparison with October:** in Test 2 (October 2026), ChatGPT and Google AI did not mention self check-in, and in Test 4 TAVI could not answer the trip-level question. In this retest, all three tools mentioned it unprompted. The October results are kept as dated observations, but they no longer reproduce.

**Finding:** the same question produced different answers about one month apart, so general-purpose assistants are not a stable basis for pre-trip requirements; this supports NFR4 (consistency) and FR3 (showing the official sentence). TAVI now answers trip-level questions from Sabah Parks pages, so the remaining limitations used in the proposal are that it gives no dated deadlines and covers only Sabah Parks content. Evidence 1 in the proposal is therefore based on Test 5 rather than on Test 2.

## Official references used to check the answers

- Sabah Parks Mount Kinabalu Climbing guide (2027 Booking Status, Booking Procedure, Documents to bring): https://sabahparks.org.my/services/mount-kinabalu-climbing
- Sabah Parks Self Check-In page: https://reservation.sabahparks.org.my/v2/mountain-climbing/checkin
