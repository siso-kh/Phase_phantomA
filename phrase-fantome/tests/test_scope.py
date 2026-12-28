"""Scope: exactly one #sec-bulletin, and nothing outside it."""

from bs4 import BeautifulSoup

from extract.scope import candidates_outside, resolve_section


def test_missing_section():
    assert resolve_section(BeautifulSoup("<div></div>", "html.parser")) is None


def test_duplicate_section():
    soup = BeautifulSoup('<section id="sec-bulletin"></section><section id="sec-bulletin"></section>',
                         "html.parser")
    assert resolve_section(soup) is None


def test_single_section():
    soup = BeautifulSoup('<section id="sec-bulletin">x</section>', "html.parser")
    section = resolve_section(soup)
    assert section is not None
    assert candidates_outside(section, [soup.find("section")]) == []


def test_nodes_outside_are_returned():
    soup = BeautifulSoup('<section id="sec-bulletin"><p>x</p></section><p>y</p>', "html.parser")
    section = resolve_section(soup)
    outside = [node for node in soup.find_all("p") if node.parent is not section]
    assert candidates_outside(section, outside) == outside


def test_nodes_without_an_element_are_outside():
    class Wrapper:
        element = None

    node = Wrapper()
    assert candidates_outside(None, [node]) == [node]
