"""Client for the Space Pi Connect panel, shared by both chambers."""

import asyncio
import re
import secrets
from ipaddress import IPv4Address

import aiohttp

DOMAIN = "space_pi"
SIDES = ("left", "right")
MATERIALS = ("PLA", "PETG", "ABS", "TPU", "PA", "PC", "Свой")
PROFILES = (None, "PLA", "ABS", "PETG", "PET", "PC", "ASA", "PA", "PA-CF", "TPU")
RESET_REASONS = ("power_on", "external", "software", "panic", "interrupt_watchdog",
                 "task_watchdog", "watchdog", "deep_sleep", "brownout", "sdio",
                 "usb", "jtag", "efuse", "power_glitch", "cpu_lockup", "unknown")


class PanelError(Exception):
    """The panel is unavailable or returned an incompatible response."""


class InvalidKey(PanelError):
    """The device rejected the panel key."""


class Conflict(PanelError):
    """A cycle changed since the action was prepared."""


def device_name(identity):
    """Keep the original SpacePi-XXXX identifier for pairing and registry keys."""
    return f"Space Pi {identity.removeprefix('SpacePi-')}"


def local_host(value):
    """Accept an mDNS hostname or a private LAN IPv4 address, never a URL."""
    host = value.strip().lower().rstrip(".")
    if re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.local", host):
        return host
    ip = IPv4Address(host)
    if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_reserved or ip.is_link_local:
        raise ValueError("Expected a LAN address")
    return str(ip)


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _telemetry(obj, allow_offline=False):
    """Decode only verified J26 formats. Keep invalid readings separate from zero."""
    version = obj["version"]
    rx = bool(re.fullmatch(r"0\.[56]\.\d+-rx1", version))
    monitor = bool(re.fullmatch(r"0\.4\.\d+-tx1", version))
    if (obj.get("source") != "j26-tx1" or obj.get("readOnly") is not monitor
            or not (rx or monitor) or (rx and obj.get("control") != "rx1")):
        raise PanelError("Unsupported Space Pi firmware")
    if not _integer(obj.get("now"), 0, 0xFFFFFFFF):
        raise PanelError("Invalid ESP clock")
    # Only passive polling may accept a live ESP with a silent controller.
    # Discard *all* chamber fields, even if stale data came with the reply.
    if (allow_offline and obj.get("connected") is False
            and obj.get("valid_ms") == 0 and obj.get("board_ms") is None
            and all(isinstance(c, dict) and c.get("channel") == f"J{14+i}"
                    for i, c in enumerate(obj["chambers"]))):
        return [dict(demo=False, rx1=False, offline=True, running=None, remaining=None,
                     material_name=None, target=None, temperature=None, humidity=None,
                     can_start=False) for _ in SIDES]
    if (obj.get("connected") is not True or not _integer(obj.get("valid_ms"), 1, 5500)
            or not _integer(obj.get("faults"), 0, 65535)
            or not _integer(obj.get("board_ms"), 0, 0xFFFFFFFF)):
        raise PanelError("Waiting for fresh chamber data")
    result = []
    for side, c in enumerate(obj["chambers"]):
        if not isinstance(c, dict) or c.get("channel") != ("J14", "J15")[side]:
            raise PanelError("Unexpected chamber order")
        temp, rh = c.get("temp_c"), c.get("rh_pct")
        sensor_ok = (_integer(c.get("sensor_flags"), 0, 0)
                     and not obj["faults"] & (0x40 << side)
                     and type(temp) in (float, int) and -40 <= temp <= 120
                     and type(rh) in (float, int) and 0 <= rh <= 100)
        target, minutes, seconds = c.get("target_c"), c.get("minutes"), c.get("seconds")
        profile, auto, running = c.get("profile"), c.get("auto_rh"), c.get("running")
        settings_ok = (_integer(target, 45, 75) and _integer(minutes, 30, 2880)
                       and minutes % 30 == 0 and _integer(seconds, 0, 172800)
                       and (profile is None or _integer(profile, 1, 9))
                       and type(auto) is bool and _integer(obj.get("units"), 0, 0))
        if not settings_ok:
            target = minutes = profile = auto = None
        if not settings_ok or type(running) is not bool or obj["faults"]:
            running = None
        result.append(dict(
            source="j26-tx1", demo=False, rx1=rx, faults=obj["faults"],
            temperature=temp if sensor_ok else None, humidity=rh if sensor_ok else None,
            target=target, minutes=minutes, material=profile, auto_rh=auto,
            material_name=PROFILES[profile or 0], running=running,
            remaining=None if running is None else seconds if running else 0,
            can_start=rx and sensor_ok and running is False and auto is False,
        ))
    return result


def parse_state(obj, *, allow_offline=False):
    """Keep only the data needed by HA. Never forward history or credentials."""
    if (not isinstance(obj, dict) or not isinstance(obj.get("version"), str)
            or not isinstance(obj.get("chambers"), list) or len(obj["chambers"]) != 2):
        raise PanelError("Invalid panel response")
    if obj.get("demo") is False:
        return _telemetry(obj, allow_offline)
    if obj.get("demo") is not True:
        raise PanelError("Unknown panel mode")
    chambers = obj["chambers"]
    now = obj.get("now")
    if (type(now) is not int or now < 0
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
        self.admin = False
        self._clock = None
        self._previous = None
        self._revision = secrets.randbits(30)

    async def request(self, path, body=None):
        headers = {"X-Space-Key": self._key} if self._key else {}
        if path == "state" and body is None:
            headers["X-SP-History"] = "0"  # Legacy firmware ignores this hint.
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
        self.admin = info.get("admin") is True
        return info["ap"]

    async def read(self, *, allow_offline=False):
        try:
            raw = await self.request("state")
            data = parse_state(raw, allow_offline=allow_offline)
        except PanelError:
            self._previous = None
            raise
        if raw["demo"] is False:
            reason, boot = raw.get("reset_reason"), raw.get("boot_id")
            diag = data[0]["_diagnostics"] = {
                "esp_uptime": raw["now"], "board_ms": raw.get("board_ms"),
                "boot_id": boot if _integer(boot, 0, 0xFFFFFFFF) else None,
                "reset_reason": reason if reason in RESET_REASONS else None,
            }
            if data[0].get("offline"):
                self._previous = None
                self.version = raw["version"]
                return data
            # RX1 has no cycle ID. Invalidate open forms across reboots, setting
            # changes and restarts, while keeping them open across sensor updates.
            clock = (raw["board_ms"], raw["now"])
            previous = self._previous
            if previous and (self.version != raw["version"]
                             or previous[0]["_diagnostics"]["boot_id"] != diag["boot_id"]
                             or any(t < old for t, old in zip(clock, self._clock))):
                previous = None
            self._clock = clock
            fields = ("target", "minutes", "material", "auto_rh", "running", "can_start", "rx1")
            for side, c in enumerate(data):
                old = previous and previous[side]
                if (old and all(old[k] == c[k] for k in fields)
                        and (c["remaining"] or 0) <= (old["remaining"] or 0)):
                    c["revision"] = old["revision"]
                else:
                    self._revision = (self._revision + 1) & 0x7FFFFFFF
                    c["revision"] = self._revision
        self._previous = data if raw["demo"] is False else None
        self.version = raw["version"]
        return data

    async def command(self, payload):
        reply = await self.request("control", payload)
        if not isinstance(reply, dict) or reply.get("demo") is not True:
            raise PanelError("Unexpected control response")
        return parse_state(reply)

    async def drying(self, side, chamber, start, params):
        """Check the controller snapshot, spend a permit once, then poll only."""
        if self.version == "0.5.0-rx1" and not self.admin:
            raise InvalidKey
        if not chamber.get("rx1") or (start and not chamber["can_start"]):
            raise Conflict
        status = await self.request("rx1", {"op": "status"})
        if (not isinstance(status, dict) or not _integer(status.get("rc"), 0, 0)
                or not _integer(status.get("permit"), 1, 0x7FFFFFFF)
                or not _integer(status.get("faults"), 0, 0)
                or not isinstance(status.get("chambers"), list) or len(status["chambers"]) != 2):
            raise PanelError("No current controller status")
        snapshot = status["chambers"][side]
        expected = dict(target=chamber["target"], minutes=chamber["minutes"],
                        active=0 if start else chamber["target"])
        if not isinstance(snapshot, dict) or any(
                type(snapshot.get(k)) is not int or snapshot[k] != v for k, v in expected.items()):
            raise Conflict
        reply = await self.request("rx1", dict(op="job" if start else "stop", side=side,
                                               permit=status["permit"], **params))
        if (not isinstance(reply, dict) or type(reply.get("rc")) is not int
                or reply["rc"] not in (0, 11)):
            raise PanelError("No command acknowledgement")
        for attempt in range(6):
            if attempt:
                await asyncio.sleep(0.55)
            state = await self.read()
            c = state[side]
            if (c.get("rx1") and c["running"] is start
                    and all(c[k] == v for k, v in params.items())):
                return state
        raise PanelError("No telemetry confirmation")
