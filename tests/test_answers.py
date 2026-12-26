import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from answers import HELP, answer, load, summary  # noqa: E402

DATA = load(ROOT / "Trifid_Campaign_Demo.csv")


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What was the CTR on June 3?", "Click rate on 3 June: 2.46%."),
        ("clicks on 10th of june", "Clicks on 10 June: 520."),
        ("How much did we spend?", "Spend: $2,030."),
        ("Which platform had the most clicks?", "Instagram had the highest clicks: 1,560."),
        ("Which platform had the best CPC?", "YouTube had the lowest cost per click: $0.49."),
        ("Which day had the lowest impressions?", "1 June had the lowest impressions: 12,000."),
        ("Clicks on Facebook", "Clicks on Facebook: 800."),
        ("Compare clicks for Facebook and Google", "Clicks: Facebook 800, Google 870."),
        ("Clicks on June 25", "There is no data for that day."),
        ("Facebook clicks on June 1", "Facebook did not run on 1 June."),
        ("What is the weather?", HELP),
    ],
)
def test_answers_come_from_the_data(question, expected):
    assert answer(question, DATA) == expected


def test_trend():
    assert answer("How did impressions change?", DATA).startswith("Impressions rose 83%")


def test_rates_use_totals():
    assert summary(DATA)["ctr"] == pytest.approx(4120 / 173500 * 100)


def test_page_opens_and_answers():
    page = AppTest.from_file(str(ROOT / "trifid_dashboard.py"), default_timeout=30).run()
    assert not page.exception
    page.text_input[0].set_value("clicks on Facebook").run()
    assert page.success[0].value == "Clicks on Facebook: 800."
    page.multiselect[0].set_value([]).run()
    assert not page.exception and page.info
