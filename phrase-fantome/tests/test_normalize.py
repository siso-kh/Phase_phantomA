"""Normalization: no separator, metadata removed, NFC, spaces collapsed."""

from bs4 import BeautifulSoup

from extract.normalize import normalize, normalize_node, normalize_text, normalize_text_node


def test_text_is_stable():
    for sample in ("", "a", "  hello   world  ", "Café", "a\nb\tc"):
        assert normalize(normalize(sample)) == normalize(sample)


def test_no_separator_between_nodes():
    soup = BeautifulSoup("<div>Hello   world</div>", "html.parser")
    assert normalize(soup.find("div")) == "Hello world"


def test_comment_is_dropped():
    soup = BeautifulSoup("<div>Hello <!-- comment --> world</div>", "html.parser")
    assert normalize(soup.find("div")) == "Helloworld"


def test_metadata_nodes_are_removed():
    html = ("<div><b id=\"info-A\">Bulletin officiel</b> Hello "
            "<time datetime=\"2026-01-01T00:00:00Z\">t</time>"
            "<span aria-labelledby=\"x\">label</span><span id=\"x\">aria</span>"
            "<script>no</script></div>")
    result = normalize(html)
    # The aria target, the time node and the info label go. The visible text stays.
    assert result == "Hellolabel"
    assert "aria" not in result and "no" not in result


def test_html_string_is_parsed():
    assert normalize("<x>y</x>") == "y"


def test_normalize_node_on_a_plain_string():
    assert normalize_node("foo") == "foo"


def test_plain_text_node():
    assert normalize_text_node("  a   b  ") == "a b"
    assert normalize_text("  a   b  ") == "a b"


def test_object_without_text():
    class Empty:
        descendants = []

    assert normalize(Empty()) == ""
