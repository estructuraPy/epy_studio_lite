"""The declared flow of the launcher."""

from __future__ import annotations

import pytest

from epy_studio._core import _workflow


def test_the_flow_picks_an_editor_then_packages_the_project() -> None:
    steps = _workflow.load().steps
    assert [step.action for step in steps] == [
        "choose_editor",
        "package_project",
    ]
    assert all(step.app_id == "" for step in steps)
    assert steps[-1].title == ("Package", "Empaquetar")


def test_stages_start_inside_the_steps() -> None:
    flow = _workflow.load()
    assert all(0 <= first < len(flow.steps) for first, _t in flow.stages)


def test_guide_shapes_are_english_pairs() -> None:
    flow = _workflow.load()
    assert flow.guide_steps()[0][0] == "Editor"
    assert flow.guide_stages()[0] == (0, "Write")


def test_labels_are_read_in_both_languages() -> None:
    flow = _workflow.load()
    assert flow.label("view_menu", "en") == "View"
    assert flow.label("view_menu", "es") == "Ver"


def test_an_undeclared_label_is_refused() -> None:
    with pytest.raises(KeyError):
        _workflow.load().label("nope", "en")


def test_translations_cover_every_guide_text() -> None:
    flow = _workflow.load()
    spanish = flow.translations()
    for title, hint in flow.guide_steps():
        assert spanish[title] and spanish[hint]
    assert spanish["Back"] == "Atrás"


def test_a_step_names_exactly_one_performer() -> None:
    title = {"en": "T", "es": "T"}
    with pytest.raises(ValueError, match="exactly one"):
        _workflow._step({"title": title, "hint": title})
    with pytest.raises(ValueError, match="exactly one"):
        _workflow._step(
            {"app": "a", "action": "b", "title": title, "hint": title}
        )


def test_a_missing_declaration_is_loud(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        _workflow, "workflow_path", lambda: tmp_path / "absent.epyson"
    )
    with pytest.raises(FileNotFoundError, match="workflow declaration"):
        _workflow.load()
