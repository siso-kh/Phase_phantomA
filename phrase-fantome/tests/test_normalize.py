from extract.normalize import normalize


def test_idempotent():
    samples = ["", "a", "  hello   world  ", "Café", "a\nb\tc"]
    for s in samples:
        assert normalize(normalize(s)) == normalize(s)


def test_no_separator():
    from bs4 import BeautifulSoup
    html = "<div>Hello   world</div>"
    soup = BeautifulSoup(html, "html.parser")
    assert normalize(soup.find("div")) == "Hello world"
