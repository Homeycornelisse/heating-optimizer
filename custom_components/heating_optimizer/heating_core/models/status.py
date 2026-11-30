"""Life cycle of every learned model and the conclusions drawn from it.

A learned value is not either "known" or "unknown". Between those lie the
stages a model goes through while it learns, and the stages after it was
good but stopped fitting. Every learned model reports one of these, with the
reason, so the screen can say *why* a result is (not yet) given and so
dependent calculations can decide whether they may rely on it.

Rule used throughout the core: only a model in :data:`RELIABLE` may carry a
judgement (points in the heating score, a negative verdict, a control
decision whose safety depends on it). A ``provisional`` model may be shown,
with its band, but nothing firm is concluded from it.
"""

from __future__ import annotations

from enum import StrEnum


class ModelStatus(StrEnum):
    NOT_CONFIGURED = "not_configured"  # an input the model needs is not set up
    INSUFFICIENT_DATA = "insufficient_data"  # set up, but there is (almost) no data yet
    COLLECTING = "collecting"  # data arrives, not enough to fit anything
    LEARNING = "learning"  # enough days, but not the variation the model needs
    PROVISIONAL = "provisional"  # a fit exists, but validation or band is too weak to rely on
    VALIDATED = "validated"  # validated on unseen data, within the range it has seen
    DEGRADED = "degraded"  # was validated, recent data no longer fits
    RELEARNING = "relearning"  # deliberately reset after a structural change
    INVALID = "invalid"  # the data contradict the model (e.g. more gas when warmer)


#: States from which a judgement may be drawn.
RELIABLE = frozenset({ModelStatus.VALIDATED})
