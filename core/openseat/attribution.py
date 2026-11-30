# SPDX-License-Identifier: GPL-3.0-or-later
"""Speaker attribution honesty (SPEC §4).

Diarization produces labels (``unknown-1``, ``unknown-2``, ...). A label
becomes a name only through an explicit verification step — never by
guessing, never from a single ambiguous observation. Overlaps are
preserved as overlaps. Action items stay unassigned when attribution
is ambiguous.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SpeakerLabel:
    label: str
    verified_name: str | None = None
    verified_by: str | None = None  # who/what established the name

    @property
    def verified(self) -> bool:
        return self.verified_name is not None

    @property
    def display(self) -> str:
        return self.verified_name if self.verified else self.label


@dataclass
class Segment:
    label: str
    text: str
    start_ms: int
    end_ms: int
    overlap: bool = False

    def attribution(self, tracker: "AttributionTracker") -> dict:
        return tracker.resolve(self.label, overlap=self.overlap)


@dataclass
class ActionItem:
    text: str
    assignee: str | None = None
    speaker_label: str | None = None
    ambiguous: bool = False

    @property
    def assigned(self) -> bool:
        return self.assignee is not None


@dataclass
class AttributionTracker:
    _labels: dict[str, SpeakerLabel] = field(default_factory=dict)
    _counter: int = 0
    segments: list[Segment] = field(default_factory=list)
    action_items: list[ActionItem] = field(default_factory=list)

    def new_label(self) -> str:
        self._counter += 1
        label = f"unknown-{self._counter}"
        self._labels[label] = SpeakerLabel(label=label)
        return label

    def ensure_label(self, label: str) -> SpeakerLabel:
        if label not in self._labels:
            self._labels[label] = SpeakerLabel(label=label)
        return self._labels[label]

    def verify_name(self, label: str, name: str, verified_by: str) -> SpeakerLabel:
        """The ONLY way a label gains a name: an explicit verification."""
        entry = self.ensure_label(label)
        entry.verified_name = name
        entry.verified_by = verified_by
        return entry

    def resolve(self, label: str, overlap: bool = False) -> dict:
        entry = self.ensure_label(label)
        return {
            "label": label,
            "display": entry.display,
            "verified": entry.verified and not overlap,
            "verified_name": entry.verified_name if not overlap else None,
            "overlap": overlap,
        }

    def add_segment(self, label: str, text: str, start_ms: int, end_ms: int,
                    overlap: bool = False) -> Segment:
        self.ensure_label(label)
        seg = Segment(label=label, text=text, start_ms=start_ms,
                      end_ms=end_ms, overlap=overlap)
        self.segments.append(seg)
        return seg

    def create_action_item(self, text: str, candidate_labels: list[str] | None = None,
                           ambiguous: bool = False) -> ActionItem:
        """Assign only when exactly one candidate label is verified and
        the attribution is not ambiguous; otherwise leave unassigned."""
        candidates = candidate_labels or []
        assignee = None
        speaker_label = candidates[0] if len(candidates) == 1 else None
        if not ambiguous and speaker_label is not None:
            entry = self.ensure_label(speaker_label)
            if entry.verified:
                assignee = entry.verified_name
        item = ActionItem(
            text=text,
            assignee=assignee,
            speaker_label=speaker_label,
            ambiguous=ambiguous or len(candidates) != 1,
        )
        self.action_items.append(item)
        return item
