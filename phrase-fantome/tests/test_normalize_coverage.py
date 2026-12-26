from bs4 import BeautifulSoup, Comment
from extract.normalize import normalize_text, _is_skip


def test_normalize_comment():
    html = "<div>Hello <!-- comment --> world</div>"
    assert normalize_text(BeautifulSoup(html, "html.parser").find("div")) == "Helloworld"


def test_is_skip_non_tag():
    assert _is_skip("not a tag") is False
