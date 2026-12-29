from backend.extraction.remove_guesses import remove_guessed_dose
from tests.unit.test_safety_checks import med

WORDS = "paracetamol two times a day".split()


def test_a_dose_taken_from_the_frequency_words_is_blanked():
    guessed = med(dose_at=[1, 1], dose_qty=1, freq_at=[1, 4])
    assert remove_guessed_dose(WORDS, guessed).dose_qty is None


def test_a_dose_written_inside_a_pattern_stays():
    pattern = med(dose_at=[1, 1], dose_qty=1, freq_at=[1, 1])
    assert remove_guessed_dose("Dolo 1-0-1".split(), pattern).dose_qty == 1


def test_a_dose_with_its_own_words_stays():
    said = med(dose_at=[0, 0], dose_qty=1, freq_at=[1, 4])
    assert remove_guessed_dose("ek two times a day".split(), said).dose_qty == 1
