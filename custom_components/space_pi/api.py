"""Client for the Space Pi Connect demo panel, shared by both chambers."""

import asyncio
import re
from ipaddress import IPv4Address

import aiohttp

DOMAIN = "space_pi"
SIDES = ("left", "right")
MATERIALS = ("PLA", "PETG", "ABS", "TPU", "PA", "PC", "Свой")


class PanelError(Exception):
    """The panel is unavailable or returned an incompatible response."""


class InvalidKey(PanelError):
    """The device rejected the panel key."""


class Conflict(PanelError):
    """A cycle changed since the action was prepared."""


def local_host(value):
    """Accept an mDNS hostname or a private LAN IPv4 address, never a URL."""
    host = value.strip().lower().rstrip(".")
    if re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.local", host):
        return host
    ip = IPv4Address(host)
    if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_reserved or ip.is_link_local:
        raise ValueError("Expected a LAN address")
    return str(ip)


def parse_state(obj):
    """Keep only the demo data needed by HA. Never forward history or credentials."""
    if not isinstance(obj, dict) or obj.get("demo") is not True:
        raise PanelError("Expected a demo panel")
    chambers = obj.get("chambers")
    now = obj.get("now")
    if (type(now) is not int or now < 0 or not isinstance(chambers, list)
            or not isinstance(obj.get("version"), str)
            or not re.fullmatch(r"0\.[23]\.\d+", obj["version"])):
        raise PanelError("Expected Space Pi Connect 0.2.x or 0.3.x")
    result = []
    for c in chambers:
        if not isinstance(c, dict) or any(type(c.get(k)) is not int for k in (
            "temp", "rh", "target", "minutes", "material", "revision", "end"
        )):
            raise PanelError("Invalid chamber")
        if not (0 <= c["rh"] <= 1000 and 0 <= c["temp"] <= 1000
                and 0 <= c["material"] < len(MATERIALS) and 45 <= c["target"] <= 75
                and 30 <= c["minutes"] <= 2880 and c["minutes"] % 30 == 0
                and c["revision"] >= 0 and
                (c["end"] == 0 or 0 < c["end"] - now <= c["minutes"] * 60)):
            raise PanelError("Invalid values")
        result.append(dict(
            temperature=c["temp"] / 10, humidity=c["rh"] / 10,
            target=c["target"], minutes=c["minutes"], material=c["material"],
            revision=c["revision"], remaining=max(0, c["end"]-now),
        ))
    return result


class Panel:
    def __init__(self, session, host, key):
        self.session = session
        self.host = local_host(host)
        self._key = key
        self.version = None

    async def request(self, path, body=None):
        headers = {"X-Space-Key": self._key} if self._key else {}
        if body is not None:
            headers["X-SP-Client"] = "panel"
        try:
            async with asyncio.timeout(6):
                async with self.session.request(
                    "POST" if body is not None else "GET",
                    f"http://{self.host}/api/{path}", json=body, headers=headers,
                    allow_redirects=False,
                ) as response:
                    if response.status == 401:
                        raise InvalidKey
                    if response.status == 409:
                        raise Conflict
                    if response.status != 200 or not 0 < (response.content_length or 0) <= 32768:
                        raise PanelError("Bad panel response")
                    return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise PanelError("Panel unavailable") from err

    async def identify(self):
        info = await self.request("network")
        if (not isinstance(info, dict) or info.get("local") is not False
                or not isinstance(info.get("ap"), str)
                or not re.fullmatch(r"SpacePi-[A-F0-9]{4}", info["ap"])):
            raise PanelError("Use the home network address")
        return info["ap"]

    async def read(self):
        raw = await self.request("state")
        data = parse_state(raw)
        self.version = raw["version"]
        return data

    async def command(self, payload):
        return parse_state(await self.request("control", payload))
