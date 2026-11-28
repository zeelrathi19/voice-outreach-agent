import pytest

from outreach.emails import is_valid_email, normalize_email
from outreach.models import Lead
from outreach.personalize import email_domain


@pytest.mark.parametrize(
    ("heard", "written"),
    [
        ("priya dot s at the rate antino dot com", "priya.s@antino.com"),
        ("Priya.S@Antino.com", "priya.s@antino.com"),
        ("hr underscore team at claapstech dot com", "hr_team@claapstech.com"),
    ],
)
def test_spoken_email_is_written_out(heard, written):
    assert normalize_email(heard) == written
    assert is_valid_email(written)


def test_garbled_email_is_flagged():
    assert not is_valid_email(normalize_email("priya at antino"))


def test_email_domain_from_known_email_or_website():
    assert email_domain(Lead(email="info@antino.com")) == "antino.com"
    assert email_domain(Lead(website="https://www.kumaran.com/careers")) == "kumaran.com"
    assert email_domain(Lead()) == ""
