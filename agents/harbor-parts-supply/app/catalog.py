"""A deterministic parts catalog for Harbor Parts Supply, a fictional distributor.

Everything here is invented. The catalog is fixed data and the matcher is plain
keyword matching, so the same request always produces the same quote, a call
costs nothing, and the agent runs with no model key at all. That keeps the
example about the A2A side - a task, its progress, an artifact - rather than
about the matching.

`plan_quote` is the whole interface: request text in, a list of progress steps
and a finished markdown quote out.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

# The two warehouses quoted from. Lead time is business days to the shop.
WAREHOUSES = {
    "bayside": ("Bayside", 1),
    "valley": ("Valley", 3),
}
# A part with no stock anywhere is still quoted, as a factory order.
FACTORY_LEAD_DAYS = 10


@dataclass(frozen=True)
class Bike:
    brand: str
    model: str
    kind: str  # "cargo" | "e-bike" | "hybrid" | "cruiser" | "kids"
    years: tuple[int, int]  # first and last model year, inclusive

    @property
    def label(self) -> str:
        first, last = self.years
        span = str(first) if first == last else f"{first} to {last}"
        return f"{self.brand} {self.model} ({span})"


@dataclass(frozen=True)
class Part:
    sku: str
    name: str
    category: str
    price: float  # trade price to the shop, USD
    fits: tuple[Bike, ...]
    stock: dict[str, int] = field(default_factory=dict)
    note: str = ""


DRIFTWOOD_HAUL_1 = Bike("Driftwood", "Haul", "cargo", (2019, 2021))
DRIFTWOOD_HAUL_2 = Bike("Driftwood", "Haul", "cargo", (2022, 2025))
KESTREL_SWIFT = Bike("Kestrel", "Swift", "e-bike", (2020, 2024))
KESTREL_SWIFT_OLD = Bike("Kestrel", "Swift", "e-bike", (2017, 2019))
TIDEWATER_LOOP = Bike("Tidewater", "Loop", "hybrid", (2018, 2025))
SANDPIPER_CRUISE = Bike("Sandpiper", "Cruise", "cruiser", (2016, 2025))
MINNOW_20 = Bike("Minnow", "20", "kids", (2019, 2025))

BIKES = (
    DRIFTWOOD_HAUL_1,
    DRIFTWOOD_HAUL_2,
    KESTREL_SWIFT,
    KESTREL_SWIFT_OLD,
    TIDEWATER_LOOP,
    SANDPIPER_CRUISE,
    MINNOW_20,
)

PARTS = (
    Part(
        "HPS-MC-4820",
        "Driftwood DC-48 motor controller (48 V, 20 A)",
        "motor controller",
        189.00,
        (DRIFTWOOD_HAUL_1,),
        {"bayside": 3, "valley": 5},
        "Uses the 6-pin connector. Keep the old controller's display cable.",
    ),
    Part(
        "HPS-MC-4825",
        "Driftwood DC-48X motor controller (48 V, 25 A)",
        "motor controller",
        224.00,
        (DRIFTWOOD_HAUL_2, DRIFTWOOD_HAUL_1),
        {"bayside": 0, "valley": 2},
        "Fits 2019 to 2021 frames only with the HPS-AD-06 adapter harness ($18), "
        "because those frames use the older 6-pin connector.",
    ),
    Part(
        "HPS-MC-3615",
        "Kestrel K-36 motor controller (36 V, 15 A)",
        "motor controller",
        146.00,
        (KESTREL_SWIFT, KESTREL_SWIFT_OLD),
        {"bayside": 4, "valley": 1},
    ),
    Part(
        "HPS-BT-4817",
        "Driftwood 48 V 17.5 Ah frame battery",
        "battery",
        612.00,
        (DRIFTWOOD_HAUL_1, DRIFTWOOD_HAUL_2),
        {"bayside": 1, "valley": 0},
        "Ships by ground only (lithium).",
    ),
    Part(
        "HPS-BT-3614",
        "Kestrel 36 V 14 Ah down-tube battery",
        "battery",
        489.00,
        (KESTREL_SWIFT,),
        {"bayside": 0, "valley": 0},
        "Ships by ground only (lithium).",
    ),
    Part(
        "HPS-CH-48",
        "48 V 4 A smart charger",
        "charger",
        79.00,
        (DRIFTWOOD_HAUL_1, DRIFTWOOD_HAUL_2),
        {"bayside": 6, "valley": 4},
    ),
    Part(
        "HPS-CH-36",
        "36 V 3 A charger",
        "charger",
        59.00,
        (KESTREL_SWIFT, KESTREL_SWIFT_OLD),
        {"bayside": 8, "valley": 2},
    ),
    Part(
        "HPS-BP-HD2",
        "Heavy-duty hydraulic brake pads (pair)",
        "brake pads",
        24.00,
        (DRIFTWOOD_HAUL_1, DRIFTWOOD_HAUL_2, KESTREL_SWIFT),
        {"bayside": 40, "valley": 25},
    ),
    Part(
        "HPS-BP-MR1",
        "Mechanical rim brake pads (pair)",
        "brake pads",
        9.50,
        (TIDEWATER_LOOP, SANDPIPER_CRUISE, MINNOW_20),
        {"bayside": 60, "valley": 30},
    ),
    Part(
        "HPS-CN-10E",
        "10-speed e-bike chain",
        "chain",
        34.00,
        (DRIFTWOOD_HAUL_1, DRIFTWOOD_HAUL_2, KESTREL_SWIFT, KESTREL_SWIFT_OLD),
        {"bayside": 12, "valley": 9},
    ),
    Part(
        "HPS-TR-2024C",
        "20 x 2.4 in cargo tire, puncture-resistant",
        "tire",
        46.00,
        (DRIFTWOOD_HAUL_1, DRIFTWOOD_HAUL_2),
        {"bayside": 7, "valley": 10},
    ),
    Part(
        "HPS-TR-70038",
        "700 x 38c hybrid tire",
        "tire",
        31.00,
        (TIDEWATER_LOOP,),
        {"bayside": 15, "valley": 20},
    ),
    Part(
        "HPS-DS-LCD3",
        "LCD3 handlebar display",
        "display",
        68.00,
        (DRIFTWOOD_HAUL_1, KESTREL_SWIFT_OLD),
        {"bayside": 0, "valley": 3},
    ),
)

# Words a request might use for each category, longest first within a phrase.
CATEGORY_WORDS = {
    "motor controller": ("motor controller", "controller", "ecu", "motor control"),
    "battery": ("battery", "batteries", "pack"),
    "charger": ("charger", "charging"),
    "brake pads": ("brake pad", "brake pads", "brakes", "brake"),
    "chain": ("chain",),
    "tire": ("tire", "tyre", "tires", "tyres", "flat"),
    "display": ("display", "screen", "lcd"),
}
KIND_WORDS = {
    "cargo": ("cargo", "longtail", "box bike"),
    "e-bike": ("e-bike", "ebike", "electric bike", "e bike"),
    "hybrid": ("hybrid",),
    "cruiser": ("cruiser",),
    "kids": ("kids", "kid's", "child"),
}


@dataclass(frozen=True)
class Request:
    """What could be read out of the request text."""

    category: str | None
    brand: str | None
    model: str | None
    kind: str | None
    year: int | None

    def describe_bike(self) -> str:
        parts = [str(self.year)] if self.year else []
        if self.brand:
            parts.append(self.brand)
        if self.model:
            parts.append(self.model)
        if self.kind and not self.model:
            parts.append(f"{self.kind} bike" if self.kind != "e-bike" else "e-bike")
        return " ".join(parts) or "an unspecified bike"


@dataclass(frozen=True)
class QuotePlan:
    """The steps to report while working, and the finished quote."""

    steps: tuple[str, ...]
    quote_markdown: str
    matched_skus: tuple[str, ...]


def _contains(text: str, word: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text) is not None


def parse_request(text: str) -> Request:
    lowered = text.casefold()
    category = next(
        (
            name
            for name, words in CATEGORY_WORDS.items()
            if any(_contains(lowered, word) for word in words)
        ),
        None,
    )
    brand = next(
        (bike.brand for bike in BIKES if _contains(lowered, bike.brand.casefold())), None
    )
    model = next(
        (
            bike.model
            for bike in BIKES
            if (brand is None or bike.brand == brand) and _contains(lowered, bike.model.casefold())
        ),
        None,
    )
    kind = next(
        (name for name, words in KIND_WORDS.items() if any(_contains(lowered, w) for w in words)),
        None,
    )
    year_match = re.search(r"\b(20[0-3]\d)\b", lowered)
    year = int(year_match.group(1)) if year_match else None
    return Request(category, brand, model, kind, year)


def _bike_matches(bike: Bike, request: Request) -> bool:
    if request.brand and bike.brand != request.brand:
        return False
    if request.model and bike.model != request.model:
        return False
    if request.kind and not (request.brand or request.model) and bike.kind != request.kind:
        return False
    return not (request.year and not (bike.years[0] <= request.year <= bike.years[1]))


def find_parts(request: Request) -> list[tuple[Part, Bike]]:
    """Parts in the requested category that fit the described bike, best first.

    A part's first listed bike is the one it was made for; a part that only fits
    as a secondary fit (an adapter is needed, say) ranks after it.
    """
    if request.category is None:
        return []
    matches: list[tuple[int, Part, Bike]] = []
    for part in PARTS:
        if part.category != request.category:
            continue
        for rank, bike in enumerate(part.fits):
            if _bike_matches(bike, request):
                matches.append((rank, part, bike))
                break
    matches.sort(key=lambda m: (m[0], m[1].price))
    return [(part, bike) for _rank, part, bike in matches]


def _availability(part: Part) -> tuple[str, int]:
    """Where the part ships from and in how many business days."""
    for key, (name, days) in WAREHOUSES.items():
        if part.stock.get(key, 0) > 0:
            count = part.stock[key]
            return f"{count} in stock at the {name} warehouse", days
    return "Out of stock at both warehouses; factory order", FACTORY_LEAD_DAYS


def _days(days: int) -> str:
    return "1 business day" if days == 1 else f"{days} business days"


def quote_reference(text: str) -> str:
    """A stable reference for the same request, so a demo can be re-run."""
    digest = hashlib.sha256(text.strip().casefold().encode()).hexdigest()
    return f"HPS-Q{int(digest[:8], 16) % 100000:05d}"


def plan_quote(text: str) -> QuotePlan:
    """Work out the progress steps and the quote for one request."""
    request = parse_request(text)
    reference = quote_reference(text)
    steps: list[str] = ["Reading the request"]

    if request.category is None:
        known = ", ".join(sorted(CATEGORY_WORDS))
        steps.append("Could not tell which part is needed")
        return QuotePlan(
            tuple(steps),
            "\n".join(
                [
                    f"**Harbor Parts Supply** (ref {reference})",
                    "",
                    "We couldn't tell which part you need. We quote these parts: "
                    f"{known}. Send the part and the bike's brand, model and year, "
                    "and we'll quote it.",
                ]
            ),
            (),
        )

    steps.append(f"Matching the bike: {request.describe_bike()}")
    found = find_parts(request)
    noun = request.category
    plural = "s" if len(found) != 1 and not noun.endswith("s") else ""
    steps.append(
        f"{len(found)} compatible {noun}{plural} found" if found else f"No compatible {noun} found"
    )
    if not found:
        return QuotePlan(
            tuple(steps),
            "\n".join(
                [
                    f"**Harbor Parts Supply** (ref {reference})",
                    "",
                    f"We have no {noun} listed for {request.describe_bike()}. "
                    "If you send the brand, model and year from the frame sticker, "
                    "we'll check with the manufacturer.",
                ]
            ),
            (),
        )

    steps.append("Checking stock at the Bayside and Valley warehouses")
    steps.append("Preparing the quote")

    lines = [f"**Quote from Harbor Parts Supply** (ref {reference})", ""]
    for index, (part, bike) in enumerate(found[:2]):
        where, days = _availability(part)
        heading = "Recommended" if index == 0 else "Alternative"
        lines += [
            f"**{heading}: {part.name}**, SKU {part.sku}",
            f"- Price: ${part.price:,.2f} each (trade price to the shop)",
            f"- Availability: {where}, arrives in {_days(days)}",
            f"- Fits: {bike.label}",
        ]
        if part.note:
            lines.append(f"- Note: {part.note}")
        lines.append("")
    if not (request.brand or request.model or request.year):
        lines.append(
            "Compatibility depends on the bike: send its brand, model and year to "
            "confirm the right part."
        )
    lines.append("Quote valid for 7 days. Order by 2 PM for same-day dispatch.")
    return QuotePlan(tuple(steps), "\n".join(lines).strip(), tuple(p.sku for p, _ in found[:2]))


__all__ = [
    "BIKES",
    "PARTS",
    "QuotePlan",
    "Request",
    "find_parts",
    "parse_request",
    "plan_quote",
    "quote_reference",
]
