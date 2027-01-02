"""Which address counts as the visitor's, and that nobody can make one up."""

from __future__ import annotations

import pytest
from starlette.requests import Request

from api.visitors import UNKNOWN, visitor_address

PROXY = "10.0.0.1"
HEADER = "X-Forwarded-For"


def seen(*forwarded: str, sender: str = PROXY) -> str:
    headers = [(b"x-forwarded-for", value.encode()) for value in forwarded]
    return visitor_address(Request({"type": "http", "headers": headers, "client": (sender, 1)}))


@pytest.fixture
def behind_a_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VISITOR_ADDRESS_HEADER", HEADER)


@pytest.fixture
def no_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VISITOR_ADDRESS_HEADER", "")


def test_the_sender_counts_without_a_proxy(no_proxy: None):
    assert seen(sender="203.0.113.7") == "203.0.113.7"


def test_made_up_headers_are_all_one_visitor_without_a_proxy(no_proxy: None):
    assert {seen(f"203.0.113.{number}") for number in range(10)} == {UNKNOWN}


def test_the_header_counts_once_the_setting_names_it(behind_a_proxy: None):
    assert seen("203.0.113.7") == "203.0.113.7"


@pytest.mark.parametrize("forwarded", [("1.1.1.1, 203.0.113.7",), ("1.1.1.1", "203.0.113.7")])
def test_only_what_the_proxy_added_counts(behind_a_proxy: None, forwarded: tuple[str, ...]):
    assert seen(*forwarded) == "203.0.113.7"


def test_the_sender_counts_if_the_header_is_missing(behind_a_proxy: None):
    assert seen() == PROXY


@pytest.mark.parametrize("with_port", ["203.0.113.7:51234", "203.0.113.7:51235"])
def test_the_port_makes_no_other_visitor(behind_a_proxy: None, with_port: str):
    assert seen(with_port) == "203.0.113.7"


@pytest.mark.parametrize(
    "address",
    ["2001:db8:1:2::7", "2001:db8:1:2:aaaa::1", "[2001:db8:1:2::7]", "[2001:db8:1:2::7]:51234"],
)
def test_addresses_of_one_ipv6_connection_are_one_visitor(behind_a_proxy: None, address: str):
    assert seen(address) == "2001:db8:1:2::/64"


def test_an_ipv4_address_written_as_ipv6_is_the_same_visitor(behind_a_proxy: None):
    assert seen("::ffff:203.0.113.7") == "203.0.113.7"


@pytest.mark.parametrize("nonsense", ["", "somebody", "1.2.3", "a:b"])
def test_whatever_is_no_address_is_one_visitor(behind_a_proxy: None, nonsense: str):
    assert seen(nonsense) == UNKNOWN
