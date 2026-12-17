"""The commercial flow the launcher guides a newcomer through.

The steps, their stages and every label live in
``_config/_settings/workflow.epyson`` with both languages side by side,
so this module only reads and shapes them. Each step names the catalog
application that performs it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

__all__ = ["Step", "Workflow", "load", "workflow_path"]


@dataclass(frozen=True)
class Step:
    """One step of the flow.

    A step is performed either by a catalog application (``app_id``) or
    by an action of this window (``action``, for example packaging the
    project); exactly one of the two is declared.

    Attributes:
        app_id: The catalog application that performs it, or ``""``.
        title: English title and its Spanish counterpart.
        hint: English instruction and its Spanish counterpart.
        action: The window action that performs it, or ``""``.
    """

    app_id: str
    title: tuple[str, str]
    hint: tuple[str, str]
    action: str = ""


@dataclass(frozen=True)
class Workflow:
    """The declared flow.

    Attributes:
        steps: The steps in order.
        stages: ``(first step index, (English, Spanish) title)`` pairs.
        labels: Interface texts by key, each as ``(English, Spanish)``.
    """

    steps: tuple[Step, ...]
    stages: tuple[tuple[int, tuple[str, str]], ...]
    labels: dict[str, tuple[str, str]]

    def label(self, key: str, language: str) -> str:
        """Return one interface text in ``language``.

        Args:
            key: A key of :attr:`labels`.
            language: ``"en"`` or ``"es"``.

        Returns:
            The text.

        Raises:
            KeyError: When the key is not declared; a missing label is a
                broken declaration, not something to default.
        """
        english, spanish = self.labels[key]
        return spanish if language == "es" else english

    def guide_steps(self) -> list[tuple[str, str]]:
        """Return ``(title, hint)`` pairs in English, as the guide wants."""
        return [(step.title[0], step.hint[0]) for step in self.steps]

    def guide_stages(self) -> list[tuple[int, str]]:
        """Return ``(first step, English title)`` pairs for the guide."""
        return [(first, title[0]) for first, title in self.stages]

    def translations(self) -> dict[str, str]:
        """Return the English-to-Spanish map of every declared text."""
        pairs = [step.title for step in self.steps]
        pairs += [step.hint for step in self.steps]
        pairs += [title for _first, title in self.stages]
        pairs += list(self.labels.values())
        return dict(pairs)


def workflow_path() -> Path:
    """Return the declaration file, frozen or from source."""
    return (
        Path(__file__).resolve().parent.parent
        / "_config"
        / "_settings"
        / "workflow.epyson"
    )


def _pair(text: dict[str, Any]) -> tuple[str, str]:
    """Return a ``{"en", "es"}`` mapping as an ordered pair."""
    return str(text["en"]), str(text["es"])


def _step(item: dict[str, Any]) -> Step:
    """Shape one declared step, refusing one with no performer or two."""
    app_id = str(item.get("app", ""))
    action = str(item.get("action", ""))
    if bool(app_id) == bool(action):
        raise ValueError(
            f"step {item['title']['en']!r} must declare exactly one of "
            "'app' and 'action'."
        )
    return Step(app_id, _pair(item["title"]), _pair(item["hint"]), action)


def load() -> Workflow:
    """Read the declared flow.

    Raises:
        FileNotFoundError: When the declaration did not reach the bundle;
            raised rather than defaulted, like the catalog.
    """
    path = workflow_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"the workflow declaration is missing: {path}. It ships inside "
            f"_config/ and a build without it shows no guide."
        )
    raw = json.loads(path.read_text(encoding="utf-8"))
    steps = tuple(_step(item) for item in raw["steps"])
    stages = tuple(
        (int(item["first_step"]), _pair(item["title"]))
        for item in raw["stages"]
    )
    labels = {key: _pair(value) for key, value in raw["labels"].items()}
    return Workflow(steps, stages, labels)
