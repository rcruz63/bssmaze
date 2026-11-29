"""Tarea 15.2: el camino ganador completo cabe en tiempos razonables a 2400 y 9600 baudios."""

import playtest_baud

INTRO_BUDGET_SECONDS_2400 = 12.0  # Hasta la primera sala; más sería agotar a un juez.
TOTAL_BUDGET_SECONDS_9600 = 15.0


def test_winning_path_reaches_victory_and_fits_the_time_budgets() -> None:
    test = playtest_baud.new_playtest(playtest_baud.first_winning_seed())
    assert test.play()
    sizes = [size for _, size in test.sizes]
    assert playtest_baud.seconds(sum(sizes[:4]), 2400) <= INTRO_BUDGET_SECONDS_2400
    assert playtest_baud.seconds(sum(sizes), 9600) <= TOTAL_BUDGET_SECONDS_9600


def test_report_lists_both_speeds() -> None:
    test = playtest_baud.new_playtest(playtest_baud.first_winning_seed())
    test.play()
    assert "2400 baud" in "\n".join(playtest_baud.report(test))
