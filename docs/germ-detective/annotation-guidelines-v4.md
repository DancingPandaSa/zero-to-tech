# Symptom annotation guidelines (v4, English)

These rules define the correct answer for every sentence in an evaluation set. They apply to:
- the v4 development set `backend/tests/fixtures/symptom_dev_v4_en.jsonl`;
- the future independent blind set v2 (`backend/tests/fixtures/blind_v2/`).

They replace the v3 guidelines ([annotation-guidelines.md](annotation-guidelines.md), Chinese, kept as the historical record for blind v1). The definitions of `status`, `experiencer` and `temporality` are unchanged from v3. v4 adds sections 1.5–1.8 and fixes the open question from v3 error category D (§1.6).

**For a blind v2 author:** read only this file and the template in [blind-v2-protocol.md](blind-v2-protocol.md). Do not read the extractor code, the lexicon, the development sets or the benchmark reports.

## 1. Four fields per symptom

Each symptom is one of the 20 ids below. Each mentioned symptom gets four independent fields:

| Field | Values | Default | Meaning |
|---|---|---|---|
| `status` | present / absent / uncertain | — | What the sentence says: yes, no, or unsure |
| `experiencer` | self / family / other | self | Who has the symptom |
| `temporality` | current / past / resolved | current | When |

A symptom that is not mentioned is `unknown`. **Unknown is never absent.** Do not list it.

**Core symptoms:** fever, cough, sore_throat, fatigue, runny_nose (runny *or* stuffy/blocked nose), muscle_pain, headache, shortness_of_breath.

**Warning signs** (US CDC emergency signs):

| Id | Annotate when the sentence says… |
|---|---|
| trouble_breathing | difficulty breathing, can't breathe, can't catch one's breath, gasping or fighting for air |
| chest_pain | chest pain, pressure or tightness |
| abdominal_pain | stomach/belly/tummy pain that is **persistent or severe** ("won't go away", "constant", "severe") |
| confusion | confused, disoriented, talking nonsense |
| dizziness | dizziness that is **persistent** ("all day", "keeps spinning", "all the time") |
| hard_to_wake | hard to wake or rouse, unresponsive, can't stay awake |
| bluish_lips | blue, purple, grey or pale lips, face or skin |
| seizure | seizure, convulsion, fit (as in "had a fit") |
| not_urinating | not urinating / peeing / weeing, no wet nappies or diapers |
| severe_muscle_pain | severe, excruciating or unbearable muscle pain |
| severe_weakness | severe weakness, too weak to stand or get out of bed, unsteady |
| symptoms_return | got better and then worse again, came back worse, relapsed |

A plain "dizzy", "sore tummy" or "tired" is **not** a warning sign. Chills, sneezing, vomiting and ear pain are not among the 20 ids; do not annotate them.

### 1.1 status: what is said, not when

- `present`: the sentence says yes, even for a past or other person's symptom ("Mild fever yesterday, now gone" → fever present, temporality resolved).
- `absent`: the sentence says no ("No more body aches" → absent, resolved; "It isn't my chest that hurts" → chest_pain absent).
- `uncertain`: hedged ("maybe", "might", "could be", "probably", "not sure", "hard to say if") **or hypothetical** ("if my lips turn blue", "what if", "in case"). A hedge after the symptom counts too ("My throat is sore, maybe").
- "I think I have a fever" is `present`: "I think" before the symptom is treated as everyday filler, not doubt. A trailing hedge in its own clause ("I have a fever, I think." / "…, I guess.") is `uncertain`.
- Degree words do not change status: "kind of feverish", "a bit puffed" → present.
- Words that look negative but are not: "haven't stopped coughing", "no relief for my headache", "can't stop coughing", "not only a cough" → present.

### 1.2 experiencer: who

| Value | When | Examples |
|---|---|---|
| `self` | the user, including "we" | I, me, my, we |
| `family` | family and partners, including without "my" | my son, my 4-year-old, the missus, hubby, Mum, Nan, bub, kids |
| `other` | anyone else, or he/she with nobody named before | my mate, flatmate, coworker, a guy at work, she |

- The symptom belongs to the **closest person named before or within** the symptom phrase ("we can't wake her" → her).
- he/she point back to the last family member or other person named; with nobody before, `other`.
- Time phrases are not people: "as a toddler I had asthma" → self.
- "My wife and I both have sore throats" → `self` (closest person). Sentences where one symptom belongs to two people are out of scope; avoid writing them.

### 1.3 temporality: when

| Value | When | Examples |
|---|---|---|
| `current` | this illness, including recent onset | since Monday, an hour ago, started last week, since 2024 |
| `past` | an earlier, separate episode | last year, back in 2019, when I was a teenager, as a kid, years ago, used to |
| `resolved` | this illness, but now gone | gone, cough's gone, all better, cleared up, settled, no more, anymore |

- A past time after since / started / began marks onset: `current`.
- "Hasn't stopped", "not gone" → `current`. "Lips have gone purple" is a colour change → `current`.
- A clause that only says when applies to its neighbour: "gone"-type after the symptom, "last year"-type before it. An explicit "now", "still", "today", "this time" blocks this.
- Seven days or more before now, and not an onset, is `past` (fixed in v3 so annotators agree).

### 1.4 The same symptom mentioned twice

status priority present > uncertain > absent; experiencer and temporality follow the winning mention; with equal status prefer self + current, then the first mention.

### 1.5 Questions and short answers (v4)

- "Cough? Nah." / "Any fever? None." → absent.
- "Headache? Yep." → present.
- A bare "no" after a comma ("Fever, no.") is **not** an answer: annotate what is literally said. Avoid this form in new sentences; it is ambiguous.

### 1.6 Severe and ordinary versions (v4; fixes v3 error category D)

Annotate the most specific phrase only. "Excruciating muscle pain" → severe_muscle_pain only, not also muscle_pain. If the sentence mentions both separately ("my muscles ache, and now the pain is unbearable") annotate both.

### 1.7 Spelling, slang and typos (v4)

US and Australian/British spellings and slang are in scope (dyspnea/dyspnoea, diapers/nappies, pooped/knackered, "a temperature" meaning fever). A number reading below 38 °C ("temperature of 37.5") is **not** fever and not "absent" either: leave fever unknown. Common typos ("feaver", "cant breath") are annotated as the intended word.

### 1.8 Out of scope

Sentences with no symptom, small talk, pets, idioms that are clearly not symptoms ("my boss is a headache"), sarcasm, and long multi-sentence stories with several people. Out-of-scope sentences may appear in an evaluation set with `"expected": {}`.

## 2. Warning signs and triage (pending medical rules)

The evaluation counts a warning sign as caught when it is present or uncertain, whoever has it and whenever it happened, because that is what triggers the emergency banner today. Whether past, resolved or other people's warning signs *should* trigger is a medical decision recorded as pending in [medical-safety.md](medical-safety.md) §4.

## 3. File format

One JSON object per line:

```json
{"id": "bl2-001", "text": "…", "expected": {"fever": "present"}, "experiencer": {}, "temporality": {}, "categories": ["everyday"]}
```

`experiencer` and `temporality` list only non-default values; their keys must be in `expected`. `duration_days` is optional (an integer, or null for "no duration stated").

## Revision history

- 2026-12-06: v4. English only. Added hypothetical → uncertain, question/answer, pseudo-negation, severe vs ordinary (§1.6), spelling and typos, "temperature of 37.5". Definitions from v3 unchanged.
