"""Who asks, by the address of the request. Only the public demo needs to know."""

from __future__ import annotations

import os
from ipaddress import IPv4Address, IPv6Address, ip_address, ip_network
from typing import Optional

from fastapi import Request

# Everyone whose address can't be known is one visitor together.
UNKNOWN = "unknown"
_FORWARDED_FOR = "x-forwarded-for"


def visitor_address(request: Request) -> str:
    """From the header that the host's proxy sets, but only if VISITOR_ADDRESS_HEADER names it."""
    trusted_header = os.getenv("VISITOR_ADDRESS_HEADER")
    if trusted_header and trusted_header in request.headers:
        return _counted_as(_last_value(request, trusted_header))
    # Without that setting the server may have taken the address from this header, which anyone
    # can send: uvicorn does so for a proxy on the same computer.
    if not trusted_header and _FORWARDED_FOR in request.headers:
        return UNKNOWN
    return _counted_as(request.client.host if request.client else "")


def _last_value(request: Request, header: str) -> str:
    """A proxy adds what it saw at the end. All before that can come from the visitor."""
    return request.headers.getlist(header)[-1].rpartition(",")[2].strip()


def _counted_as(text: str) -> str:
    """One IPv6 connection has billions of addresses, which share their first half."""
    address = _address_in(text)
    if address is None:
        return UNKNOWN
    if isinstance(address, IPv6Address):
        if address.ipv4_mapped:
            return str(address.ipv4_mapped)
        return str(ip_network((address.packed, 64), strict=False))
    return str(address)


def _address_in(text: str) -> Optional[IPv4Address | IPv6Address]:
    """Some proxies add the port, such as "203.0.113.7:51234" or "[2001:db8::7]:51234"."""
    without_port = text.rpartition(":")[0]
    for candidate in (text, without_port):
        try:
            return ip_address(candidate.strip("[]"))
        except ValueError:
            continue
    return None
