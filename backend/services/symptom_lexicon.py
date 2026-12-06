"""English vocabulary for rule-based symptom extraction (data only).

The matching logic lives in services/nlp/ and services/symptom_extractor.py.
Terms are lowercase. The previous bilingual vocabulary (v2, v3) is archived unchanged in
research/extractor_versions/. Lines marked "v4" were added for v4, from the error categories in
docs/germ-detective/symptom-extractor-v4.md (US and Australian/British everyday English included).

" ... " inside a term allows up to 3 words in between: "lips ... blue" matches
"lips are turning blue". A negation inside the gap still counts ("lips are not blue" is absent).
" ~ " allows up to 6 words. Use it only when both parts are specific.
A space also matches a hyphen ("stuffed up" = "stuffed-up").
A term starting with "'" may follow a letter directly: "'s gone" matches "cough's gone".
"""

GAP = " ... "
LONG_GAP = " ~ "

# Core symptoms shown as cards in the UI and asked about in follow-up questions.
CORE_SYMPTOMS = (
    "fever",
    "cough",
    "sore_throat",
    "fatigue",
    "runny_nose",
    "muscle_pain",
    "headache",
    "shortness_of_breath",
)

# Emergency warning signs. Wording and sources are in data/medical_knowledge.json.
RED_FLAGS = (
    "trouble_breathing",
    "chest_pain",
    "abdominal_pain",
    "confusion",
    "dizziness",
    "hard_to_wake",
    "bluish_lips",
    "seizure",
    "not_urinating",
    "severe_muscle_pain",
    "severe_weakness",
    "symptoms_return",
)

ALL_SYMPTOMS = CORE_SYMPTOMS + RED_FLAGS

SYMPTOM_TERMS = {
    "fever": [
        "fever", "fevers", "feverish", "febrile", "high temperature", "running a temperature",
        # v4: clinical, everyday, AU/UK "a temperature", common typos
        "pyrexia", "pyrexial", "burning up", "a temperature", "slight temperature", "high temp", "a temp",
        "feaver", "fevor",
    ],
    "cough": [
        "cough", "coughs", "coughing", "coughed", "dry cough", "wet cough",
        "coughin",  # v4 typo
    ],
    "sore_throat": [
        "throat ... sore", "throat ... scratchy", "throat ... hurts", "throat ... killing",
        "sore throat", "sore throats", "sorethroat", "throat pain", "throat hurts", "painful throat", "scratchy throat",
        # v4
        "throat ... hurt", "throat ... raw", "raw throat", "throat ~ sandpaper", "pharyngitis", "hurts to swallow",
        "painful to swallow", "sore throught", "sore thoat",
    ],
    "fatigue": [
        "fatigue", "fatigued", "tired", "tiredness", "exhausted", "exhaustion", "weakness",
        "lethargic", "no energy", "worn out", "run down", "run-down", "drained",
        # v4: US / AU / UK slang
        "lethargy", "knackered", "pooped", "wiped out", "wrecked", "zonked", "shattered",
    ],
    "runny_nose": [
        # CDC lists "runny or stuffy nose" as one symptom.
        "nose ... running", "runny nose", "running nose", "nose is running", "rhinorrhea", "nasal discharge",
        "sniffles", "sniffle", "sniffly", "stuffy nose", "stuffed up nose", "blocked nose", "nasal congestion",
        "congested",
        # v4
        "rhinorrhoea", "snotty nose", "blocked up nose", "blocked up", "stuffed up", "noses running",
    ],
    "muscle_pain": [
        "muscle pain", "muscle pains", "muscle ache", "muscle aches", "aching muscles", "sore muscles",
        "muscles ... sore", "muscles ... ache", "body ache", "body aches", "myalgia", "achy",
        # v4
        "myalgias", "aching all over", "sore all over", "everything aches", "aches and pains",
    ],
    "headache": [
        "head ... hurts", "head ... pounding",
        "headache", "headaches", "head ache", "head hurts", "head is pounding",
        # v4
        "head ... hurt", "head ... killing", "pounding head", "splitting head", "migraine", "migraines", "headach",
    ],
    "shortness_of_breath": [
        "shortness of breath", "short of breath", "breathless", "out of breath", "winded",
        # v4: clinical (US / AU spelling), AU "puffed", typos
        "dyspnea", "dyspnoea", "breathlessness", "puffed", "out of puff", "shortnes of breath", "short of breathe",
    ],
    "trouble_breathing": [
        "trouble breathing", "difficulty breathing", "difficult breathing", "hard to breathe",
        "can't breathe", "cannot breathe", "can not breathe", "unable to breathe", "struggling to breathe",
        "gasping for air", "gasping for breath",
        # v4: paraphrases and the common "breath" for "breathe" typo
        "can't catch my breath", "cannot catch my breath", "can't get my breath", "can't get enough air",
        "fighting for every breath", "fighting for breath", "fighting for air", "struggling for breath",
        "struggling for air", "laboured breathing", "labored breathing", "can barely breathe",
        "can hardly breathe", "not able to breathe", "can't breath", "cannot breath", "hard to breath",
        # v4: any possessive, not only "my" ("my son can't catch his breath")
        "can't catch ... breath", "cannot catch ... breath", "can't get ... breath",
    ],
    "chest_pain": [
        "chest ... hurts",
        "sitting on my chest", "weight on my chest", "pressure on my chest",
        "chest pain", "chest pressure", "chest tightness", "tight chest", "pain in my chest", "pressure in my chest",
        # v4
        "chest pains", "chest ... hurt", "chest ... tight", "chest ... heavy", "crushing ... chest", "pain in ... chest",
        "tightness in ... chest", "pressure in ... chest", "sitting on ... chest", "weight on ... chest",
        "pressure on ... chest",
    ],
    "abdominal_pain": [
        "stomach pain ... won't go away", "abdominal pain ... won't go away",
        "pain in my stomach ... won't go away", "pain in my belly ... won't go away", "stomachache ... won't go away",
        "persistent abdominal pain", "severe abdominal pain", "persistent stomach pain", "severe stomach pain",
        # v4: persistent or severe only (CDC wording); a plain "sore tummy" is not a warning sign
        "tummy pain ... won't go away", "belly pain ... won't go away", "tummy ache ... won't go away",
        "constant stomach pain", "constant tummy pain", "constant belly pain", "constant abdominal pain",
        "severe tummy pain", "severe belly pain", "severe pain in ... stomach", "severe pain in ... belly",
        "severe pain in ... tummy", "severe pain in ... abdomen", "stomach ... won't stop hurting",
        "pain in ... stomach ... won't go away", "pain in ... belly ... won't go away",
    ],
    "confusion": [
        "confused", "confusion", "disoriented",
        # v4
        "disorientated", "delirious", "muddled", "talking nonsense", "not making sense",
        "doesn't know where he is", "doesn't know where she is", "don't know where i am",
    ],
    "dizziness": [
        "dizzy all the time", "always dizzy",
        "persistent dizziness", "constantly dizzy", "keep feeling dizzy", "keeps feeling dizzy",
        # v4: persistent only (CDC wording); a plain "dizzy" is not a warning sign
        "dizzy all day", "dizzy for hours", "can't stop feeling dizzy", "keeps getting dizzy",
        "room keeps spinning", "room won't stop spinning",
    ],
    "hard_to_wake": [
        "can't wake up", "cannot wake up", "hard to wake", "won't wake up", "unable to wake",
        "can't stay awake", "cannot stay awake", "unable to stay awake",
        # v4
        "hard to rouse", "difficult to wake", "difficult to rouse", "can't wake her", "can't wake him",
        "cannot wake her", "cannot wake him", "won't wake", "unresponsive", "unrousable",
    ],
    "bluish_lips": [
        # v4: "lips ~" (long gap) so "lips and fingertips are turning grey" matches
        "lips ~ blue", "lips ~ bluish", "lips ~ gray", "lips ~ grey", "lips ~ pale", "lips ~ purple",
        "face ... blue", "face ... bluish", "face ... purple", "skin ... bluish", "skin ... gray", "skin ... grey",
        "blue lips", "bluish lips", "lips are blue", "lips turning blue", "gray lips", "grey lips",
        "blue face", "bluish face", "bluish skin", "gray skin", "grey skin", "blue nail beds",
        "purple lips", "blue around the lips", "blue around the mouth",  # v4
    ],
    "seizure": [
        "seizure", "seizures", "convulsion", "convulsions",
        # v4: AU/UK "fit" (only in these forms, so "fit and well" is not a seizure)
        "convulsing", "seizing", "had a fit", "having a fit", "having fits", "febrile fit",
    ],
    "not_urinating": [
        "haven't urinated", "have not urinated", "haven't peed", "have not peed",
        "hasn't peed", "has not peed", "hasn't urinated", "has not urinated", "not peeing",
        "not urinating", "no urine", "can't pee", "cannot pee", "unable to urinate",
        # v4: AU/UK "wee" and "nappy", US "diaper"
        "haven't had a wee", "hasn't had a wee", "haven't weed", "hasn't weed", "not weeing",
        "haven't needed to pee", "haven't needed to wee", "hasn't had a wet nappy", "haven't had a wet nappy",
        "no wet nappies", "no wet nappy", "dry nappies", "no wet diapers", "no wet diaper", "dry diapers",
    ],
    "severe_muscle_pain": [
        "severe muscle pain", "severe body aches", "severe muscle aches",
        "excruciating muscle pain", "agonising muscle pain", "agonizing muscle pain", "unbearable muscle pain",  # v4
    ],
    "severe_weakness": [
        "severe weakness", "extremely weak", "unsteady", "can't stand up", "cannot stand up",
        # v4
        "too weak to", "can barely stand", "can hardly stand", "can't get out of bed", "cannot get out of bed",
    ],
    "symptoms_return": [
        "got better then worse", "got better and then worse", "improved but came back", "came back worse",
        "getting worse again", "better ~ came back",
        "got worse again", "back and worse", "worse again", "relapsed",  # v4
    ],
}

# v4: phrases that look like a symptom term but are not one; blanked out before terms are matched.
# A temperature followed by a number is a measurement (read separately), not the word "fever".
NOT_SYMPTOMS = [
    "temperature of", "temp of", "temperature is", "temp is", "temperature was", "temp was",
    "normal temperature", "room temperature", "tired of", "chest ... congested", "chest congestion",
]

# Negation cues: a symptom after one of these in the same clause is "absent".
NEGATION_CUES = [
    "no", "not", "without", "denies", "deny", "denied", "never", "don't have", "do not have",
    "doesn't have", "does not have", "didn't have", "did not have",
    "haven't had", "have not had", "haven't", "hasn't", "free of", "negative for", "none", "neither", "nor",
    # The cue includes the pronoun so "i'm" / "i have" does not reset the scope.
    "wouldn't say i'm", "wouldn't say i have", "would not say i'm", "would not say i have",
    "don't feel", "do not feel",
    # v4: "it isn't my chest that hurts", "I wouldn't call it a sore throat"
    "it isn't", "it is not", "it wasn't", "it was not", "wouldn't call it", "would not call it",
    "wouldn't describe it as", "would not describe it as", "nah", "nope",
]

# v4: inside a gapped term ("my nose isn't running", "lips are not blue") these also negate.
# They are not general cues: "my son is not eating and has a fever" must keep the fever.
GAP_ONLY_NEGATION_CUES = ["isn't", "aren't", "wasn't", "weren't", "is not", "are not", "was not", "were not",
                          "doesn't", "does not", "don't", "do not", "didn't", "did not"]

# v4 pseudo-negation (ConText): contain a negation word but do not negate the symptom.
# "haven't stopped coughing", "no relief for my fever".
PSEUDO_NEGATIONS = [
    "haven't stopped", "hasn't stopped", "have not stopped", "has not stopped", "no relief", "no better",
    "not better", "no improvement", "not improving", "not getting better", "not only", "no matter",
    "not going away", "nothing helps", "not helping",
]

# Uncertainty cues: the symptom is "uncertain", never "present".
# Hypothetical ("if", "what if", "in case") counts as uncertain: still a warning sign, never "absent".
UNCERTAINTY_CUES = [
    "maybe", "might", "possibly", "perhaps", "not sure", "unsure", "not certain",
    "don't know if", "do not know if", "don't think", "do not think",
    # v4
    "could be", "may have", "probably", "hard to say", "hard to tell if", "can't tell if", "no idea if",
    "no idea whether", "not sure whether", "wondering if", "if", "what if", "in case",
]

# v4: "as if" / "even if" are comparisons or concessions, not hypothetical.
PSEUDO_UNCERTAINTY = ["as if", "as though", "even if"]

# A new affirmation after a negation cue ends the negation's scope:
# "no fever and I have a cough" → cough is present.
SCOPE_RESET_CUES = [
    "i have", "i've got", "i got", "i've had", "i had", "i feel", "i am", "i'm", "but have", "and have",
    "also have", "just", "only",
    "and has", "but has", "also has",  # v4
]

# A negation word that is the whole rest of the clause negates the symptom before it: "fever no".
POSTPOSED_NEGATIONS = ("no", "not", "none")

# v4: a clause that is only an answer or a hedge changes the clause before it.
# "Cough? Nah." → absent (only right after a question mark). "A sore throat, maybe." → uncertain.
NEGATIVE_ANSWERS = ("no", "nope", "nah", "none", "not really", "not at all", "no way", "negative", "never")
HEDGE_TAILS = ("maybe", "possibly", "perhaps", "probably", "i think", "i guess", "not sure", "not sure yet",
               "i'm not sure", "hard to tell", "hard to say")

CLAUSE_SEPARATORS = r"[.;!?\n,]|\bbut\b|\bhowever\b|\balthough\b"

NUMBER_WORDS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "a couple of": 2, "a few": 3,
}

# ----- context: who has the symptom and when ---------------------------------
# Definitions and examples: docs/germ-detective/annotation-guidelines-v4.md.
# Idea borrowed from medspaCy ConText (FAMILY, HISTORICAL), rewritten as plain data.

# A symptom belongs to the closest person mentioned before the end of the symptom phrase;
# nobody mentioned → "self". Longer cues win over shorter ones that overlap ("my son" before "my").
EXPERIENCER_CUES = {
    "family": [
        "my son", "my daughter", "my kid", "my kids", "my child", "my children", "my baby", "my toddler",
        "my boy", "my girl", "my mom", "my mum", "my mother", "my dad", "my father", "my parents",
        "my wife", "my husband", "my partner", "my boyfriend", "my girlfriend", "my brother", "my sister",
        "my grandma", "my grandmother", "my grandpa", "my grandfather", "my aunt", "my uncle", "my family",
        "our son", "our daughter", "our kid", "our kids", "our baby", "our child", "our toddler",
        # Without "my": usually still the user's own family ("Kid has a runny nose").
        "kid", "kids", "son", "daughter", "toddler", "baby", "mom", "dad", "wife", "husband",
        "grandma", "grandpa", "boyfriend", "girlfriend",
        # v4: "my 4-year-old", "my little girl", AU/UK and US family words
        "my ... year-old", "my ... year old", "my ... month-old", "our ... year-old", "my youngest", "my eldest",
        "my oldest", "little boy", "little girl", "little one", "youngest", "eldest", "mum", "nan", "nana",
        "nanna", "missus", "hubby", "partner", "bub", "bubs", "newborn", "infant", "grandson", "granddaughter",
        "grandkids", "stepson", "stepdaughter", "niece", "nephew", "cousin", "fiance", "fiancee",
    ],
    "other": [
        "friend", "coworker", "co-worker", "colleague", "roommate", "classmate", "boss", "neighbor",
        "neighbour", "teacher", "someone", "somebody",
        # v4: AU/UK "mate", "flatmate"
        "mate", "workmate", "housemate", "flatmate", "teammate", "guy at work", "someone at work",
        "people at work",
    ],
    "self": ["i", "me", "my", "myself", "mine", "we", "us", "our"],
}

# He / she point back to the last family member or other person mentioned; with nobody
# mentioned before, they are "other".
PRONOUNS = ["he", "she", "him", "his", "her"]

# Temporality cues, searched in the whole clause around the symptom.
RESOLVED_CUES = [
    "is gone", "are gone", "has gone", "have gone", "now gone", "gone now", "it's gone", "all gone",
    "went away", "gone away", "no longer", "anymore", "any more", "cleared up", "has cleared",
    "resolved", "got over", "recovered from", "has stopped", "have stopped", "stopped", "subsided",
    "disappeared", "fever broke",
    # v4: "cough's gone", AU "settled"
    "'s gone", "completely gone", "totally gone", "long gone", "all better", "no more", "settled",
    "got rid of",
]

# v4: blanked out before RESOLVED_CUES are searched: "hasn't stopped" is not "stopped",
# "lips have gone purple" is a colour change, not "gone".
NOT_RESOLVED = [
    "hasn't stopped", "haven't stopped", "has not stopped", "have not stopped", "never stopped", "not stopped",
    "hasn't gone", "has not gone", "not gone", "isn't gone", "hasn't cleared", "not cleared",
    "gone ... blue", "gone ... purple", "gone ... grey", "gone ... gray", "gone ... pale",
]

_LIFE_STAGES = ["a kid", "a child", "a baby", "a toddler", "a teenager", "a teen", "little", "young",
                "in school", "in high school"]

PAST_CUES = [
    "last year", "last month", "last week", "last winter", "last summer", "last spring", "last fall",
    "last autumn", "weeks ago", "months ago", "years ago", "a week ago", "a month ago", "a year ago",
    "as a child", "as a kid", "when i was a kid", "when i was little", "when i was young",
    "history of", "previously", "in the past", "used to", "years back", "once had",
    # v4: "when he was a baby", "as a teenager", "in high school", "ages ago"
    *[f"when {person} {stage}" for person in ("i was", "he was", "she was", "we were", "they were")
      for stage in _LIFE_STAGES],
    "as a baby", "as a toddler", "as a teenager", "as a teen", "in high school", "in primary school",
    "in grade school", "growing up", "ages ago", "a long time ago", "years earlier", "in childhood",
]

# v4: a year ("in 2018", "back in 2019") is a past time; "since 2024" is an onset (still current).
PAST_YEAR = r"(?<![a-z])(?:back )?in (?:19|20)\d\d(?!\d)"

# An explicit "now" keeps its clause current, so a time cue next door does not spill over:
# "last year I had pneumonia, now just a cough".
CURRENT_CUES = ["now", "right now", "currently", "still", "today", "tonight", "this morning", "these days",
                "this week",
                "this time", "at the moment", "this afternoon", "this arvo", "this evening"]  # v4

# A past time that marks when an ongoing symptom started is "current", not "past":
# "since last week", "started a week ago".
ONSET_BEFORE = ["since", "started", "began", "starting", "from"]
