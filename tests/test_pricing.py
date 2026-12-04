import re
from decimal import Decimal

from app import pricing
from app.pricing import PLANS, Plan, checks_for_words, ladder_problems, money, savings_pct


def test_current_price_list_makes_sense():
    assert ladder_problems() == []


def test_ladder_is_23_31_44_percent_off():
    assert [p.id for p in PLANS] == ["single", "pack10", "pack20", "pack55"]
    assert [money(p.price) for p in PLANS] == ["$6.49", "$49.99", "$89.99", "$199"]
    assert [savings_pct(p) for p in PLANS] == [0, 23, 31, 44]
    assert [money(p.per_check) for p in PLANS] == ["$6.49", "$5", "$4.50", "$3.62"]


def test_original_proposal_is_flagged():
    original = (
        Plan("single", "Single check", 1, Decimal("4.99"), "single", ""),
        Plan("pack10", "10 checks", 10, Decimal("40.99"), "pack", ""),
        Plan("pack20", "20 checks", 20, Decimal("70"), "pack", ""),
        Plan("monthly", "Monthly", 70, Decimal("240"), "monthly", ""),
    )
    problems = ladder_problems(original)
    assert any("Monthly saves only 1 points more than 20 checks" in p for p in problems), problems


def test_bigger_pack_costing_more_per_check_is_caught():
    bad = (PLANS[0], Plan("pack10", "10 checks", 10, Decimal("70"), "pack", ""))
    assert any("costs as much or more per check" in p for p in ladder_problems(bad))


def test_money_and_word_caps():
    assert [money(Decimal("4.99")), money(Decimal("240")), money(Decimal("1240.5"))] == ["$4.99", "$240", "$1,240.50"]
    assert pricing.WORDS_PER_CHECK == 10000
    assert [checks_for_words(n) for n in (0, 1800, 10000, 10001, 15000, 40000)] == [1, 1, 1, 2, 2, 4]


def test_pricing_page_lists_every_plan(client):
    page = client.get("/pricing").get_data(as_text=True)
    for text in ("Single check", "$6.49", "10 checks", "$49.99", "20 checks", "$89.99", "55 checks", "$199",
                 "save 23%", "save 31%", "save 44%", "10,000 words", "15,000-word"):
        assert text in page, text
    assert "2 checks" in page  # the worked example for a long document


def test_55_checks_is_a_one_off_pack_marked_best_value(client):
    """No subscription to set up: the 55-check option is bought once, like the other packs, and it's the best value."""
    best = pricing.best_value()
    assert (best.id, best.kind, best.checks, best.price, best.per_check) == ("pack55", "pack", 55, Decimal("199"), Decimal("3.62"))
    page = client.get("/pricing").get_data(as_text=True)
    assert page.count('class="rate-badge">Best value<') == 1
    assert re.search(r'rate-pack rate-best">\s*<th scope="row">\s*<span class="rate-name">55 checks', page)
    assert "/month" not in page and "Monthly" not in page and "Cancel anytime" not in page
    assert "Paid once, no subscription." in page and "Buy 55 checks" in page
    assert "80 checks" not in page


def test_homepage_and_nav_point_to_pricing(client):
    page = client.get("/").get_data(as_text=True)
    assert 'href="/pricing"' in page and "$6.49" in page and "from $3.62 a check" in page
