"""Load and validate data/medical_knowledge.json.

Every medical statement must point to a source. The file is validated when it is
loaded, and the app refuses to start if any entry is unsourced or untranslated.
"""

import json
import logging
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

from schemas.common import SourceRef
from services.symptom_lexicon import ALL_SYMPTOMS

logger = logging.getLogger("germ_detective.knowledge")


class LocalizedText(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    en: str = Field(min_length=1)
    zh_tw: str = Field(alias="zh-TW", min_length=1)

    def get(self, locale: str) -> str:
        return self.zh_tw if locale == "zh-TW" else self.en


class SourceEntry(BaseModel):
    org: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: HttpUrl
    shown_date: str | None = None
    retrieved: str = Field(min_length=1)

    @model_validator(mode="after")
    def require_https(self):
        if self.url.scheme != "https":
            raise ValueError(f"source url must use https: {self.url}")
        return self

    def to_ref(self) -> SourceRef:
        return SourceRef(org=self.org, title=self.title, url=str(self.url),
                         shown_date=self.shown_date, retrieved=self.retrieved)


class SourceWording(BaseModel):
    source_id: str = Field(alias="sourceId")
    text: str = Field(min_length=1)


class RedFlag(BaseModel):
    id: str
    label: LocalizedText
    source_wording: list[SourceWording] = Field(alias="sourceWording", min_length=1)


class TriageText(BaseModel):
    emergency_message: LocalizedText = Field(alias="emergencyMessage")
    general_advice: LocalizedText = Field(alias="generalAdvice")
    source_ids: list[str] = Field(alias="sourceIds", min_length=1)


class DiagnosticTestEntry(BaseModel):
    id: str
    icon: str
    title: LocalizedText
    purpose: LocalizedText
    timing: LocalizedText
    limitations: LocalizedText
    source_wording: list[SourceWording] = Field(alias="sourceWording", min_length=1)


class PreventionEntry(BaseModel):
    id: str
    icon: str
    title: LocalizedText
    text: LocalizedText
    source_wording: list[SourceWording] = Field(alias="sourceWording", min_length=1)


class MedicalKnowledge(BaseModel):
    schema_version: str = Field(alias="schemaVersion")
    reviewed_at: str = Field(alias="reviewedAt")
    translation_note: str = Field(alias="translationNote", min_length=1)
    sources: dict[str, SourceEntry]
    triage: TriageText
    red_flags: list[RedFlag] = Field(alias="redFlags")
    tests: list[DiagnosticTestEntry] = Field(min_length=1)
    prevention: list[PreventionEntry] = Field(min_length=1)

    @model_validator(mode="after")
    def check_references(self):
        cited = set(self.triage.source_ids)
        for entry in [*self.red_flags, *self.tests, *self.prevention]:
            cited |= {wording.source_id for wording in entry.source_wording}
        missing = cited - self.sources.keys()
        if missing:
            raise ValueError(f"unknown source ids: {sorted(missing)}")
        unknown_flags = {flag.id for flag in self.red_flags} - set(ALL_SYMPTOMS)
        if unknown_flags:
            raise ValueError(f"red flags not in the symptom lexicon: {sorted(unknown_flags)}")
        return self

    def source_refs(self, source_ids) -> list[SourceRef]:
        return [self.sources[source_id].to_ref() for source_id in dict.fromkeys(source_ids)]


DEFAULT_KNOWLEDGE_PATH = Path(__file__).resolve().parent.parent / "data" / "medical_knowledge.json"


def load_knowledge(path: Path = DEFAULT_KNOWLEDGE_PATH) -> MedicalKnowledge:
    try:
        knowledge = MedicalKnowledge.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except Exception:
        logger.error("stage=load_knowledge status=failed path=%s", path)
        raise
    logger.info("stage=load_knowledge status=ok path=%s red_flags=%d tests=%d prevention=%d schema=%s",
                path.name, len(knowledge.red_flags), len(knowledge.tests), len(knowledge.prevention),
                knowledge.schema_version)
    return knowledge
