"""Bilingual (English / Chinese) vocabulary for rule-based symptom extraction.

This module holds data only; the matching logic lives in symptom_extractor.py.
Terms are lowercase. Chinese terms include both Traditional and Simplified forms
because users may type either.

" ... " inside a term allows a few words (English, up to 3) or characters
(Chinese, up to 2) in between: "lips ... blue" matches "lips are turning blue",
"胸口 ... 悶" matches "胸口很悶". A negation inside the gap still counts
("lips are not blue" is absent).

" ~ " allows a longer gap (English up to 6 words, Chinese up to 6 characters). Use it
only when both parts are specific, e.g. "嘴唇 ~ 紫" for "嘴唇看起來有點紫紫的".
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
        "發燒", "發熱", "高燒", "低燒", "发烧", "发热", "高烧", "低烧",
    ],
    "cough": [
        "cough", "coughs", "coughing", "coughed", "dry cough", "wet cough",
        "咳嗽", "乾咳", "干咳", "咳痰", "咳",
    ],
    "sore_throat": [
        "throat ... sore", "throat ... scratchy", "throat ... hurts", "throat ... killing", "喉嚨 ... 痛", "喉咙 ... 痛",
        "sore throat", "sore throats", "sorethroat", "throat pain", "throat hurts", "painful throat", "scratchy throat",
        "喉嚨痛", "喉咙痛", "咽喉痛", "喉嚨不舒服", "嗓子疼", "喉嚨疼",
    ],
    "fatigue": [
        "fatigue", "fatigued", "tired", "tiredness", "exhausted", "exhaustion", "weakness",
        "lethargic", "no energy", "worn out", "run down", "run-down", "drained",
        "疲勞", "疲劳", "疲倦", "疲憊", "疲惫", "全身無力", "全身无力", "無力", "无力", "乏力", "沒力氣", "很累", "累",
    ],
    "runny_nose": [
        # CDC lists "runny or stuffy nose" as one symptom.
        "nose ... running", "runny nose", "running nose", "nose is running", "rhinorrhea", "nasal discharge",
        "sniffles", "sniffle", "sniffly", "stuffy nose", "stuffed up nose", "blocked nose", "nasal congestion",
        "congested",
        "流鼻水", "流鼻涕", "鼻水", "鼻涕", "鼻塞",
    ],
    "muscle_pain": [
        "muscle pain", "muscle pains", "muscle ache", "muscle aches", "aching muscles", "sore muscles",
        "muscles ... sore", "muscles ... ache", "body ache", "body aches", "myalgia", "achy",
        "肌肉痠痛", "肌肉酸痛", "肌肉痛", "肌肉痠", "肌肉酸", "全身痠痛", "全身酸痛", "身體痠痛", "身体酸痛", "痠痛", "酸痛",
    ],
    "headache": [
        "head ... hurts", "head ... pounding", "頭 ... 痛", "頭 ... 疼", "头 ... 痛", "头 ... 疼",
        "headache", "headaches", "head ache", "head hurts", "head is pounding",
        "頭痛", "頭疼", "头痛", "头疼",
    ],
    "shortness_of_breath": [
        "shortness of breath", "short of breath", "breathless", "out of breath", "winded",
        "呼吸急促", "呼吸短促", "氣喘", "气喘", "有點喘", "喘",
    ],
    "trouble_breathing": [
        "trouble breathing", "difficulty breathing", "difficult breathing", "hard to breathe",
        "can't breathe", "cannot breathe", "can not breathe", "unable to breathe", "struggling to breathe",
        "gasping for air", "gasping for breath",
        "上氣不接下氣", "上气不接下气", "呼吸困難", "呼吸困难", "喘不過氣", "喘不过气", "吸不到氣", "吸不到气", "無法呼吸", "无法呼吸",
    ],
    "chest_pain": [
        "chest ... hurts", "胸口 ... 痛", "胸口 ... 悶", "胸口 ... 闷", "胸口 ~ 壓", "胸口 ~ 压",
        "sitting on my chest", "weight on my chest", "pressure on my chest",
        "chest pain", "chest pressure", "chest tightness", "tight chest", "pain in my chest", "pressure in my chest",
        "胸痛", "胸悶", "胸闷", "胸口痛", "胸口悶", "胸口闷",
    ],
    "abdominal_pain": [
        "stomach pain ... won't go away", "abdominal pain ... won't go away",
        "pain in my stomach ... won't go away", "pain in my belly ... won't go away", "stomachache ... won't go away",
        "persistent abdominal pain", "severe abdominal pain", "persistent stomach pain", "severe stomach pain",
        "持續腹痛", "持续腹痛", "劇烈腹痛", "剧烈腹痛", "肚子一直痛",
    ],
    "confusion": [
        "confused", "confusion", "disoriented",
        "意識混亂", "意识混乱", "意識不清", "意识不清", "神智不清",
    ],
    "dizziness": [
        "dizzy all the time", "always dizzy",
        "persistent dizziness", "constantly dizzy", "keep feeling dizzy", "keeps feeling dizzy",
        "持續頭暈", "持续头晕", "一直頭暈", "一直头晕",
    ],
    "hard_to_wake": [
        "can't wake up", "cannot wake up", "hard to wake", "won't wake up", "unable to wake",
        "can't stay awake", "cannot stay awake", "unable to stay awake",
        "叫不醒", "醒不過來", "醒不过来", "無法保持清醒", "无法保持清醒",
    ],
    "bluish_lips": [
        "lips ... blue", "lips ... bluish", "lips ... gray", "lips ... grey", "lips ... pale",
        "face ... blue", "face ... bluish", "skin ... bluish", "skin ... gray", "skin ... grey",
        "嘴唇 ~ 紫", "嘴唇 ~ 青", "皮膚 ~ 紫", "皮肤 ~ 紫",
        "blue lips", "bluish lips", "lips are blue", "lips turning blue", "gray lips", "grey lips",
        "blue face", "bluish face", "bluish skin", "gray skin", "grey skin", "blue nail beds",
        "嘴唇發紫", "嘴唇发紫", "嘴唇發青", "嘴唇发青", "臉色發青", "脸色发青", "皮膚發紫", "皮肤发紫", "發紺", "发绀",
    ],
    "seizure": [
        "seizure", "seizures", "convulsion", "convulsions",
        "抽搐", "癲癇發作", "癫痫发作",
    ],
    "not_urinating": [
        "haven't urinated", "have not urinated", "haven't peed", "have not peed",
        "hasn't peed", "has not peed", "hasn't urinated", "has not urinated", "not peeing",
        "not urinating", "no urine", "can't pee", "cannot pee", "haven't peed", "unable to urinate",
        "無法排尿", "无法排尿", "尿不出來", "尿不出来", "都沒有尿", "都没有尿",
    ],
    "severe_muscle_pain": [
        "severe muscle pain", "severe body aches", "severe muscle aches",
        "嚴重肌肉痠痛", "严重肌肉酸痛", "肌肉劇痛", "肌肉剧痛",
    ],
    "severe_weakness": [
        "severe weakness", "extremely weak", "unsteady", "can't stand up", "cannot stand up",
        "非常虛弱", "非常虚弱", "嚴重無力", "严重无力", "站不穩", "站不稳",
    ],
    "symptoms_return": [
        "got better then worse", "got better and then worse", "improved but came back", "came back worse",
        "getting worse again", "better ~ came back",
        "好轉後又", "好转后又", "好了 ~ 又回來", "好了 ~ 又回来", "好了又復發", "好了又复发", "又變嚴重", "又变严重",
    ],
}

# Negation cues: a symptom after one of these in the same clause is "absent".
NEGATION_CUES = {
    "en": ["no", "not", "without", "denies", "deny", "denied", "never", "don't have", "do not have",
           "doesn't have", "does not have", "didn't have", "did not have",
           "haven't had", "have not had", "haven't", "hasn't", "free of", "negative for", "none", "neither", "nor",
           # The cue includes the pronoun so "i'm" / "i have" does not reset the scope.
           "wouldn't say i'm", "wouldn't say i have", "would not say i'm", "would not say i have",
           "don't feel", "do not feel"],
    "zh": ["沒有", "没有", "並沒有", "并没有", "沒", "没", "無", "无", "未", "否認", "否认", "不會", "不会", "不再", "不覺得", "不觉得"],
}

# "不" negates only when it directly precedes the symptom (不咳嗽), because it also
# appears in many unrelated words (不舒服, 不確定).
ADJACENT_ONLY_NEGATION_ZH = "不"

# Uncertainty cues: the symptom is "uncertain", never "present".
UNCERTAINTY_CUES = {
    "en": ["maybe", "might", "possibly", "perhaps", "not sure", "unsure", "not certain",
           "don't know if", "do not know if", "don't think", "do not think"],
    "zh": ["好像", "可能", "不確定", "不确定", "也許", "也许", "或許", "或许", "似乎", "不知道有沒有", "不知道有没有", "應該", "应该"],
}

# A new affirmation after a negation cue ends the negation's scope:
# "no fever and I have a cough" → cough is present.
SCOPE_RESET_CUES = {
    "en": ["i have", "i've got", "i got", "i've had", "i had", "i feel", "i am", "i'm", "but have", "and have",
           "also have", "just", "only"],
    "zh": ["我有", "還有", "还有", "而且有", "並且有", "并且有", "但有", "就是", "只有", "只是"],
}

# A negation word that is the whole rest of the clause negates the symptom before it:
# "fever no", "發燒沒有".
POSTPOSED_NEGATIONS = ("no", "not", "none", "沒有", "没有", "無", "无", "沒", "没")

# Clause boundaries. Deliberately absent:
# - the enumeration comma "、": "沒有發燒、咳嗽" negates both items;
# - 不過: it is part of 喘不過氣, and as "however" it nearly always follows a comma.
CLAUSE_SEPARATORS = r"[.;!?\n,。，；！？]|\bbut\b|\bhowever\b|\balthough\b|但是|但|可是"

NUMBER_WORDS_EN = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "a couple of": 2, "a few": 3,
}

NUMBER_CHARS_ZH = {"一": 1, "二": 2, "兩": 2, "两": 2, "三": 3, "四": 4, "五": 5,
                   "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

# ----- context: who has the symptom and when (v3) ---------------------------
# Definitions and examples: docs/germ-detective/annotation-guidelines.md.
# Idea borrowed from medspaCy ConText (FAMILY, HISTORICAL), rewritten as plain data.

# A symptom belongs to the closest person mentioned before it; nobody mentioned → "self".
# Longer cues win over shorter ones that overlap ("my son" before "my").
EXPERIENCER_CUES = {
    "family": {
        "en": ["my son", "my daughter", "my kid", "my kids", "my child", "my children", "my baby", "my toddler",
               "my boy", "my girl", "my mom", "my mum", "my mother", "my dad", "my father", "my parents",
               "my wife", "my husband", "my partner", "my boyfriend", "my girlfriend", "my brother", "my sister",
               "my grandma", "my grandmother", "my grandpa", "my grandfather", "my aunt", "my uncle", "my family",
               "our son", "our daughter", "our kid", "our kids", "our baby", "our child", "our toddler",
               # Without "my": usually still the user's own family ("Kid has a runny nose").
               "kid", "kids", "son", "daughter", "toddler", "baby", "mom", "dad", "wife", "husband",
               "grandma", "grandpa", "boyfriend", "girlfriend"],
        "zh": ["兒子", "儿子", "女兒", "女儿", "孩子", "小孩", "小朋友", "寶寶", "宝宝", "嬰兒", "婴儿",
               "媽媽", "妈妈", "我媽", "我妈", "爸爸", "我爸", "老公", "老婆", "太太", "我先生", "丈夫", "妻子",
               "男朋友", "女朋友", "哥哥", "姐姐", "姊姊", "弟弟", "妹妹", "爺爺", "爷爷", "奶奶", "外婆", "外公",
               "阿嬤", "阿嬷", "阿公", "家人", "全家"],
    },
    "other": {
        "en": ["friend", "coworker", "co-worker", "colleague", "roommate", "classmate", "boss", "neighbor",
               "neighbour", "teacher", "someone", "somebody"],
        "zh": ["朋友", "同事", "室友", "同學", "同学", "鄰居", "邻居", "老闆", "老板", "老師", "老师",
               "有人", "別人", "别人"],
    },
    "self": {
        "en": ["i", "me", "my", "myself", "mine", "we", "us", "our"],
        "zh": ["我", "自己", "本人"],
    },
}

# He / she point back to the last family member or other person mentioned; with nobody
# mentioned before, they are "other".
PRONOUNS = {"en": ["he", "she", "him", "his", "her"], "zh": ["他", "她"]}
NOT_PRONOUN_ZH = ("其他", "吉他")  # words that contain 他 but are not about a person

# Temporality cues, searched in the whole clause around the symptom.
RESOLVED_CUES = {
    "en": ["is gone", "are gone", "has gone", "have gone", "now gone", "gone now", "it's gone", "all gone",
           "went away", "gone away", "no longer", "anymore", "any more", "cleared up", "has cleared",
           "resolved", "got over", "recovered from", "has stopped", "have stopped", "stopped", "subsided",
           "disappeared", "fever broke"],
    "zh": ["好了", "已經好", "已经好", "退了", "退燒", "退烧", "沒了", "没了", "不見了", "不见了", "消失",
           "痊癒", "痊愈", "康復", "康复", "不再", "已經不", "已经不", "停了"],
}

PAST_CUES = {
    "en": ["last year", "last month", "last week", "last winter", "last summer", "last spring", "last fall",
           "last autumn", "weeks ago", "months ago", "years ago", "a week ago", "a month ago", "a year ago",
           "as a child", "as a kid", "when i was a kid", "when i was little", "when i was young",
           "history of", "previously", "in the past", "used to", "years back", "once had"],
    "zh": ["去年", "前年", "上個月", "上个月", "上禮拜", "上礼拜", "上星期", "上週", "上周", "個月前", "个月前",
           "年前", "週前", "周前", "星期前", "禮拜前", "礼拜前", "以前", "曾經", "曾经", "小時候", "小时候",
           "從前", "从前", "病史"],
}

# An explicit "now" keeps its clause current, so a time cue next door does not spill over:
# "last year I had pneumonia, now just a cough".
CURRENT_CUES = {
    "en": ["now", "right now", "currently", "still", "today", "tonight", "this morning", "these days", "this week"],
    "zh": ["現在", "现在", "目前", "還是", "还是", "仍然", "依然", "今天", "這幾天", "这几天", "最近", "這週", "这周", "這禮拜", "这礼拜", "這星期", "这星期"],
}

# "好了一點" (a bit better) is not "gone": these phrases are ignored when looking for RESOLVED_CUES.
NOT_RESOLVED_ZH = ["好了一點", "好了一点", "好了一些", "好了點", "好了点", "好了很多", "好了些"]

# A past time that marks when an ongoing symptom started is "current", not "past":
# "since last week", "started a week ago", "上禮拜開始", "從上個月".
ONSET_BEFORE = {"en": ["since", "started", "began", "starting", "from"], "zh": ["從", "从", "自從", "自从"]}
ONSET_AFTER_ZH = ["開始", "开始", "起"]
