import pytest

from life_lab.rules import RuleFamily, list_rule_presets, parse_rule


def test_parse_standard_bs_rules():
    conway = parse_rule("B3/S23")
    assert conway.family == RuleFamily.LIFE_LIKE
    assert conway.birth == frozenset({3})
    assert conway.survive == frozenset({2, 3})
    assert conway.states == 2

    legacy = parse_rule("23/36")
    assert legacy.notation == "B36/S23"
    assert legacy.name == "HighLife"


def test_parse_generations_and_wireworld():
    bb = parse_rule("G3/B2/S")
    assert bb.family == RuleFamily.GENERATIONS
    assert bb.states == 3
    assert bb.birth == frozenset({2})
    assert bb.survive == frozenset()

    sw = parse_rule("345/2/4")
    assert sw.notation == "G4/B2/S345"
    assert sw.states == 4

    ww = parse_rule("wireworld")
    assert ww.family == RuleFamily.WIREWORLD
    assert ww.states == 4


def test_invalid_rules_raise():
    for bad in ["", "B9/S23", "G2/B3/S23", "not_a_rule"]:
        with pytest.raises(ValueError):
            parse_rule(bad)


def test_list_presets_not_empty():
    presets = list_rule_presets()
    assert len(presets) >= 8
