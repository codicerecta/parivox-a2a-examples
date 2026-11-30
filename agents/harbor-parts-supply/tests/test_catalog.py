"""The catalog is the demo's script: these pin what the room will hear."""

from app.catalog import parse_request, plan_quote, quote_reference


def test_the_demo_request_quotes_the_controller_and_its_alternative():
    plan = plan_quote("Motor controller for a 2021 cargo bike. Price and delivery time?")

    assert plan.matched_skus == ("HPS-MC-4820", "HPS-MC-4825")
    assert "Recommended: Driftwood DC-48 motor controller" in plan.quote_markdown
    assert "$189.00 each" in plan.quote_markdown
    assert "3 in stock at the Bayside warehouse, arrives in 1 business day" in plan.quote_markdown
    # The alternative only fits that year with an adapter, and says so.
    assert "HPS-AD-06 adapter harness" in plan.quote_markdown
    assert plan.steps == (
        "Reading the request",
        "Matching the bike: 2021 cargo bike",
        "2 compatible motor controllers found",
        "Checking stock at the Bayside and Valley warehouses",
        "Preparing the quote",
    )


def test_the_same_request_always_gets_the_same_reference():
    text = "Motor controller for a 2021 Driftwood Haul"
    assert quote_reference(text) == quote_reference(text.upper() + "  ")
    assert plan_quote(text).quote_markdown == plan_quote(text).quote_markdown


def test_brand_model_and_year_narrow_the_match():
    request = parse_request("brake pads for a 2023 Kestrel Swift e-bike")
    assert (request.category, request.brand, request.model, request.year) == (
        "brake pads",
        "Kestrel",
        "Swift",
        2023,
    )
    assert plan_quote("brake pads for a 2023 Kestrel Swift").matched_skus == ("HPS-BP-HD2",)


def test_a_newer_frame_gets_the_newer_controller_only():
    assert plan_quote("controller for a 2024 Driftwood Haul").matched_skus == ("HPS-MC-4825",)


def test_out_of_stock_is_quoted_as_a_factory_order():
    plan = plan_quote("battery for a 2022 Kestrel Swift")
    assert "factory order, arrives in 10 business days" in plan.quote_markdown


def test_an_unknown_part_asks_for_the_part_and_bike():
    plan = plan_quote("Can you help with my bike?")
    assert plan.matched_skus == ()
    assert "couldn't tell which part" in plan.quote_markdown


def test_no_fit_says_so():
    plan = plan_quote("motor controller for a 2010 Sandpiper Cruise")
    assert plan.matched_skus == ()
    assert "No compatible motor controller found" in plan.steps
