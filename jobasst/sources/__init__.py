"""Job sources. Each module exposes fetch(queries) -> list[Posting dict]."""
from . import adzuna, jsearch, remotive

ALL = [adzuna, jsearch, remotive]
