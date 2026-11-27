"""Build the Phase 11 portfolio research report as a polished PDF."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "property_prices_urban_economics_report.pdf"
NAVY = colors.HexColor("#15324A")
BLUE = colors.HexColor("#28658B")
PALE = colors.HexColor("#EAF2F6")
GREY = colors.HexColor("#5B6670")


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=30,
            textColor=NAVY,
            alignment=TA_LEFT,
            spaceAfter=12,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=17,
            textColor=GREY,
            spaceAfter=10,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=21,
            textColor=NAVY,
            spaceBefore=2,
            spaceAfter=9,
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11.5,
            leading=15,
            textColor=BLUE,
            spaceBefore=8,
            spaceAfter=5,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=13.2,
            textColor=colors.HexColor("#25313A"),
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.5,
            textColor=GREY,
            spaceAfter=4,
        ),
        "callout": ParagraphStyle(
            "Callout",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=NAVY,
            alignment=TA_CENTER,
        ),
        "table": ParagraphStyle(
            "Table",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#25313A"),
        ),
        "table_head": ParagraphStyle(
            "TableHead",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.white,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def section_heading(text: str, style: ParagraphStyle) -> KeepTogether:
    """Protect section starts from page-header overlap after frame breaks."""
    return KeepTogether([Spacer(1, 12 * mm), Paragraph(text, style)])


def table(
    rows: list[list[str]], widths: list[float], s: dict[str, ParagraphStyle]
) -> Table:
    prepared = [
        [p(cell, s["table_head"] if row_index == 0 else s["table"]) for cell in row]
        for row_index, row in enumerate(rows)
    ]
    result = Table(prepared, colWidths=widths, repeatRows=1, hAlign="LEFT")
    result.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C4D2DA")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return result


def image(path: str, width_mm: float, height_mm: float) -> Image:
    return Image(str(ROOT / path), width=width_mm * mm, height=height_mm * mm)


def page_chrome(canvas, doc) -> None:
    canvas.saveState()
    page = canvas.getPageNumber()
    if page > 1:
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawRightString(190 * mm, 12 * mm, f"{page}")
    canvas.restoreState()


def build() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    s = styles()
    doc = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Public Transport Accessibility and Residential Property Prices in London",
        author="Shawna Mascarenhas",
    )
    frame = Frame(
        doc.leftMargin,
        doc.bottomMargin,
        doc.width,
        A4[1] - doc.bottomMargin - 28 * mm,
        id="normal",
    )
    doc.addPageTemplates(
        PageTemplate(id="report", frames=frame, onPageEnd=page_chrome)
    )
    story = []

    story += [
        Spacer(1, 24 * mm),
        p(
            "PUBLIC TRANSPORT ACCESSIBILITY AND RESIDENTIAL PROPERTY PRICES IN LONDON",
            s["title"],
        ),
        p(
            "A reproducible urban economics research platform using 448,455 residential transactions",
            s["subtitle"],
        ),
        Spacer(1, 8 * mm),
    ]
    story += [
        table(
            [
                ["Study period", "Geography", "Primary exposure", "Preferred model"],
                [
                    "2021-2025",
                    "33 Greater London authorities",
                    "Within 800 m of a rail-based station",
                    "Property controls + month and LSOA fixed effects",
                ],
            ],
            [34 * mm, 42 * mm, 45 * mm, 49 * mm],
            s,
        ),
        Spacer(1, 13 * mm),
    ]
    story += [
        p("Research question", s["h2"]),
        p(
            "How is proximity to rail-based public transport associated with residential sale prices after controlling for observable property characteristics, neighbourhood and transaction date?",
            s["callout"],
        ),
        Spacer(1, 14 * mm),
    ]
    story += [
        p("Portfolio research report", s["subtitle"]),
        p("Prepared by Shawna Mascarenhas | 7 November 2026", s["small"]),
        p(
            "All estimates are conditional associations. The study does not claim that station access causes the observed price differences.",
            s["small"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("Executive summary", s["h1"]),
        p(
            "This study combines HM Land Registry transactions, official postcode geography, London transport access points and consumer-price data to examine station proximity and residential prices. The reproducible pipeline starts with 5.15 million England and Wales records and produces 448,455 Greater London transactions for 2021-2025.",
            s["body"],
        ),
    ]
    story += [
        table(
            [
                ["Finding", "Evidence", "Interpretation"],
                [
                    "Raw station premium",
                    "10.84% within 800 m",
                    "Large unconditional difference",
                ],
                [
                    "Preferred estimate",
                    "0.53%; 95% CI -0.35% to 1.41%; p=0.237",
                    "Small and statistically indistinguishable from zero",
                ],
                [
                    "Geographic confounding",
                    "Borough-FE estimate is 8.46%",
                    "Fine neighbourhood controls materially change the result",
                ],
                [
                    "Robustness",
                    "Core 800 m checks cluster around 0.47%-0.79%",
                    "Preferred result is stable across key samples",
                ],
                [
                    "Diagnostics",
                    "Residual Moran's I 0.0766; p=0.002",
                    "Some spatial structure remains",
                ],
            ],
            [38 * mm, 62 * mm, 70 * mm],
            s,
        ),
        Spacer(1, 8 * mm),
    ]
    story += [
        p("Central conclusion", s["h2"]),
        p(
            "The apparent station premium is mostly explained by differences across small neighbourhoods and property composition. After LSOA and month fixed effects, the data support effects ranging from a modest discount to a modest premium. This is more informative than the raw comparison and demonstrates why careful spatial controls matter in urban property research.",
            s["body"],
        ),
        p("Primary limitation", s["h2"]),
        p(
            "Authenticated Energy Performance Certificate data were not available. Floor area, construction age, energy efficiency and other dwelling-quality characteristics are therefore omitted. The preferred estimate remains non-causal and may reflect residual sorting or time-varying local conditions.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("1. Motivation and research design", s["h1"]),
        p(
            "Transport accessibility is capitalised into land and housing values when households value shorter journeys and access to employment and amenities. Yet stations are not randomly located: dense, central and historically valuable neighbourhoods are also more likely to have extensive transport networks. A raw price comparison therefore mixes accessibility with location and dwelling composition.",
            s["body"],
        ),
        p("The empirical design", s["h2"]),
        p(
            "The outcome is the natural logarithm of transaction price. The primary exposure equals one when a property is within 800 metres of the nearest operational rail-based station complex. Controls include property type, new-build status and tenure. The preferred model absorbs transaction-month and 2021 LSOA fixed effects and clusters standard errors by LSOA.",
            s["body"],
        ),
    ]
    story += [
        table(
            [
                ["Model", "Added controls", "Purpose"],
                ["M1", "Station proximity only", "Unadjusted benchmark"],
                [
                    "M2",
                    "+ property type, new build, tenure",
                    "Observable dwelling composition",
                ],
                ["M3", "+ transaction month", "Market-wide timing"],
                [
                    "M4 preferred",
                    "+ LSOA fixed effects",
                    "Time-invariant small-area differences",
                ],
            ],
            [28 * mm, 75 * mm, 67 * mm],
            s,
        ),
        Spacer(1, 6 * mm),
    ]
    story += [
        p("Identification boundary", s["h2"]),
        p(
            "LSOA fixed effects compare transactions within small areas rather than across London. They remove time-invariant area-level differences but do not address property-level unobservables, endogenous household sorting, changing local conditions or anticipation of transport investment. The coefficient is therefore an adjusted association, not a causal treatment effect.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("2. Data and sample construction", s["h1"]),
        p(
            "HM Land Registry Price Paid Data supply transaction prices and core property fields. The August 2026 ONS Postcode Directory provides coordinates, LSOA and local-authority geography. London NaPTAN access points are consolidated into station complexes. ONS CPI series D7BT converts prices to constant-2024 terms for descriptive and robustness analysis.",
            s["body"],
        ),
    ]
    story += [
        table(
            [
                ["Pipeline stage", "Rows / units", "Quality evidence"],
                [
                    "Raw HMLR, 2021-2025",
                    "5,145,851 transactions",
                    "Annual files acquired and checksummed",
                ],
                [
                    "Standardised transactions",
                    "4,251,107 transactions",
                    "Cleaning exclusions audited by year",
                ],
                [
                    "Greater London analysis sample",
                    "448,455 transactions",
                    "99.9991% postcode match",
                ],
                [
                    "Transport network",
                    "574 station complexes",
                    "1,146 active rail/metro access points consolidated",
                ],
                [
                    "Preferred model",
                    "448,455 transactions; 4,993 LSOAs",
                    "No missing core-model fields",
                ],
            ],
            [53 * mm, 45 * mm, 72 * mm],
            s,
        ),
        Spacer(1, 7 * mm),
    ]
    story += [
        p("Sample profile", s["h2"]),
        table(
            [
                ["Metric", "Value"],
                ["Median nominal sale price", "GBP 515,000"],
                ["Median constant-2024 price", "GBP 549,672"],
                ["Median nearest-station distance", "592.88 m"],
                ["Transactions within 800 m", "68.42%"],
                ["Local authorities", "33"],
                ["Transaction dates", "1 Jan 2021 to 31 Dec 2025"],
            ],
            [85 * mm, 85 * mm],
            s,
        ),
        Spacer(1, 6 * mm),
    ]
    story += [
        p("Data limitations", s["h2"]),
        p(
            "The transport geography is current rather than historical. EPC-enhanced modelling remains pending because bulk EPC access requires authenticated user download. Large or licensed source files are excluded from version control, while URLs, acquisition dates, hashes, transformations and audits are retained.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("3. Descriptive evidence", s["h1"]),
        image("outputs/figures/descriptive/station_distance_descriptives.png", 166, 92),
        Spacer(1, 3 * mm),
        p(
            "Prices and composition vary strongly with station distance. Flats account for 77.9% of sales within 250 m but only 19.5% beyond 2 km. The raw relationship therefore combines accessibility with a substantial shift in dwelling type and urban form.",
            s["body"],
        ),
    ]
    story += [
        table(
            [
                [
                    "Property type",
                    "Transactions",
                    "Median price",
                    "Median distance",
                    "Within 800 m",
                ],
                ["Flat / maisonette", "242,706", "GBP 440,500", "489 m", "79.8%"],
                ["Terraced", "120,112", "GBP 570,000", "691 m", "59.9%"],
                ["Semi-detached", "65,889", "GBP 603,000", "812 m", "49.1%"],
                ["Detached", "19,748", "GBP 841,750", "858 m", "45.3%"],
            ],
            [38 * mm, 28 * mm, 34 * mm, 34 * mm, 36 * mm],
            s,
        ),
        PageBreak(),
    ]

    story += [
        section_heading("4. Main econometric results", s["h1"]),
        image("outputs/figures/models/within_800m_model_sequence.png", 166, 92),
        Spacer(1, 3 * mm),
    ]
    story += [
        table(
            [
                [
                    "Specification",
                    "Estimated difference",
                    "95% confidence interval",
                    "p-value",
                ],
                ["M1: unadjusted", "10.84%", "8.80% to 12.92%", "<0.001"],
                ["M2: property controls", "25.11%", "22.74% to 27.52%", "<0.001"],
                ["M3: + month effects", "24.89%", "22.54% to 27.29%", "<0.001"],
                ["M4: + LSOA effects", "0.53%", "-0.35% to 1.41%", "0.237"],
            ],
            [49 * mm, 39 * mm, 48 * mm, 34 * mm],
            s,
        ),
        Spacer(1, 5 * mm),
    ]
    story += [
        p("Interpretation", s["h2"]),
        p(
            "Property controls increase the coarse estimate because station-proximate sales contain more flats, which sell for less than houses. Month effects have little impact. Fine LSOA effects reduce the estimate by more than 24 percentage points, showing that comparisons across neighbourhoods drive most of the adjusted levels association. The preferred confidence interval contains zero and does not support a precisely estimated premium.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("5. Robustness analysis", s["h1"]),
        image("outputs/figures/models/robustness_binary_effects.png", 166, 108),
        Spacer(1, 3 * mm),
        p(
            "The preferred 800 m estimate is stable across real prices, flats and houses, excluding new builds, early and late subsamples, and quarter rather than month effects. The 400 m estimate is negative (-1.25%) while distance bands show no monotonic gradient. A borough-FE model produces 8.46%, underscoring the importance of fine geographic controls; it is excluded from the chart scale.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("6. Model diagnostics", s["h1"]),
        image("outputs/figures/diagnostics/residual_distribution.png", 166, 72),
        Spacer(1, 3 * mm),
    ]
    story += [
        table(
            [
                ["Diagnostic", "Result", "Implication"],
                ["Missing core fields", "0 rows", "Complete preferred sample"],
                [
                    "Maximum VIF",
                    "8.75; proximity VIF 1.00",
                    "Moderate type/tenure dependence; no proximity concern",
                ],
                [
                    "Heteroskedasticity",
                    "LM 1,589.65; p<0.001",
                    "Retain robust clustered inference",
                ],
                [
                    "RESET-style test",
                    "F 223.34; p<0.001",
                    "Conditional mean is not fully captured",
                ],
                [
                    "Residual Moran's I",
                    "0.0766; p=0.002",
                    "Modest residual spatial dependence",
                ],
                [
                    "Maximum approximate Cook's D",
                    "0.00123",
                    "No single dominant core-design observation",
                ],
            ],
            [43 * mm, 48 * mm, 79 * mm],
            s,
        ),
        Spacer(1, 5 * mm),
    ]
    story += [
        p(
            "The Q-Q plot shows heavy tails. With nearly 450,000 observations, small departures are easily detected, but the combined evidence still calls for conservative interpretation and richer dwelling-quality information.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("7. Spatial diagnostic", s["h1"]),
        image("outputs/figures/diagnostics/lsoa_residual_map.png", 132, 126),
        Spacer(1, 2 * mm),
        p(
            "The map shows LSOA residual RMSE, a measure of local unexplained price dispersion. Central London displays greater residual variation than many outer areas. Mean LSOA residuals are not mapped because they are mechanically zero after absorbing LSOA fixed effects. Moran's I is instead calculated on a reproducible 50,000-transaction sample using eight nearest neighbours and 499 permutations.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [section_heading("8. Limitations and extensions", s["h1"])]
    story += [
        table(
            [
                ["Limitation", "Why it matters", "Recommended extension"],
                [
                    "No EPC attributes",
                    "Size, age, efficiency and quality are omitted",
                    "Register authenticated EPC bulk data and report match selection",
                ],
                [
                    "Non-random station geography",
                    "Location and sorting can confound prices",
                    "Use a credible transport opening or service-change design",
                ],
                [
                    "Current station network",
                    "Historical availability may differ",
                    "Construct time-varying station/service measures",
                ],
                [
                    "Residual spatial dependence",
                    "Some local structure remains",
                    "Explore spatial covariance or finer repeat-sales designs",
                ],
                [
                    "Functional-form rejection",
                    "Linear controls may be incomplete",
                    "Test nonlinear and semi-parametric specifications",
                ],
                [
                    "Transaction data only",
                    "No rents, listings or unsold homes",
                    "Add rental and housing-supply outcomes",
                ],
            ],
            [43 * mm, 57 * mm, 70 * mm],
            s,
        ),
        Spacer(1, 8 * mm),
    ]
    story += [
        p("What the analysis can support", s["h2"]),
        p(
            "Within the observed sample and model, properties within 800 m sold for an estimated 0.53% more than otherwise comparable transactions in the same LSOA and month. The interval from -0.35% to 1.41% describes the uncertainty supported by this specification.",
            s["body"],
        ),
        p("What it cannot support", s["h2"]),
        p(
            "The analysis cannot establish that moving a property closer to transport would cause its price to rise by 0.53%, nor that new infrastructure would generate the same effect. It also cannot rule out economically modest positive or negative associations.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("9. Conclusion", s["h1"]),
        p(
            "This project demonstrates a complete empirical workflow for urban property research: acquiring and auditing public data, constructing spatial transport measures, building a reproducible econometric sample, estimating sequential models, stress-testing specifications and diagnosing residual behaviour.",
            s["body"],
        ),
        p(
            "The substantive result is cautionary. A large raw station premium does not survive fine neighbourhood adjustment. The preferred estimate is small, imprecise and stable across key 800 m robustness checks. Coarser borough controls recreate a large premium, revealing how strongly geographic aggregation shapes conclusions.",
            s["body"],
        ),
        p(
            "For investment and policy analysis, the lesson is broader than the single coefficient: transport access is intertwined with urban form, housing composition and neighbourhood quality. Credible valuation or policy conclusions require explicit spatial controls, careful uncertainty reporting and a defensible identification strategy.",
            s["body"],
        ),
        Spacer(1, 7 * mm),
        p("Reproducibility", s["h2"]),
    ]
    story += [
        table(
            [
                ["Stage", "Command"],
                ["Environment", "python -m pip install -e '.[dev]'"],
                ["Descriptive analysis", "make descriptive"],
                ["Sequential models", "make estimate-models"],
                ["Robustness", "make robustness"],
                ["Diagnostics", "make diagnostics"],
                ["Report", "make report"],
            ],
            [65 * mm, 105 * mm],
            s,
        ),
        Spacer(1, 6 * mm),
        p(
            "The repository retains machine-readable audit JSON, tidy CSV results, tested reusable functions and visually verified figures. Large raw source files remain outside version control by design.",
            s["body"],
        ),
        PageBreak(),
    ]

    story += [
        section_heading("Appendix: output register", s["h1"]),
        p("Core evidence used in this report", s["h2"]),
    ]
    outputs = [
        ["Category", "Repository output"],
        ["Sample", "outputs/tables/descriptive/sample_overview.csv"],
        ["Main models", "outputs/tables/models/within_800m_effects.csv"],
        ["Robustness", "outputs/tables/robustness/robustness_main_effects.csv"],
        ["Diagnostics", "outputs/tables/diagnostics/diagnostic_tests.csv"],
        ["Model audit", "outputs/models/model_estimation_audit.json"],
        ["Robustness audit", "outputs/models/robustness_audit.json"],
        ["Diagnostics audit", "outputs/models/diagnostics_audit.json"],
        ["Data definitions", "data/data_dictionary.csv"],
        ["Frozen specification", "config/project.yaml"],
    ]
    story += [
        table(outputs, [48 * mm, 122 * mm], s),
        Spacer(1, 8 * mm),
        p("Methodological notes", s["h2"]),
        p(
            "Percentage effects are calculated as 100 x (exp(beta) - 1). Confidence intervals use LSOA-clustered standard errors. The preferred model absorbs LSOA and transaction-month effects through alternating within-group projections. Robustness and diagnostics are interpreted jointly; isolated statistical significance is not treated as proof of a stable structural relationship.",
            s["body"],
        ),
        p(
            "Prepared as a portfolio research artifact. Source data remain subject to their original licences and publication terms.",
            s["small"],
        ),
    ]

    doc.build(story)
    print(OUTPUT)


if __name__ == "__main__":
    build()
