from enum import Enum

from pydantic import BaseModel


class Locale(str, Enum):
    fr = "fr"
    ar = "ar"


# The five maturity dimensions, reused across questions, scoring, gaps, and blockers.
DIMENSIONS = ["market", "product", "business_model", "team_org", "finance_legal"]

# Blocker domains.
DOMAINS = ["financial", "legal", "market", "technical", "organisational"]


class LocalizedText(BaseModel):
    fr: str
    ar: str

    def get(self, locale: str) -> str:
        return self.ar if locale == "ar" else self.fr
