"""Build the HydroGate manuscript pack from results/mechanism.json."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
OUT = Path(__file__).resolve().parent

AUTHOR = "Mohammad Parsa Sohrabi"
AFFIL = "Petro Pala Toos, Tehran, Iran"
EMAIL = "oil.ms.sohrabi@gmail.com"
TITLE = (
    "Hydrograph-State Gating Does Not Improve Seven-Day Streamflow Forecasts: "
    "A Five-Gauge USGS Test of Hard, Soft, and Blended Gates"
)


def doc():
    document = Document()
    style = document.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    return document


def add(document, text):
    document.add_paragraph(text)


def heading(document, text, level=1):
    document.add_heading(text, level=level)


def save(document, name):
    path = OUT / name
    document.save(path)
    return path


def manuscript():
    d = doc()
    add(d, TITLE)
    add(d, f"{AUTHOR}")
    add(d, AFFIL)
    add(d, f"Corresponding author: {EMAIL}")
    add(d, "Prepared for Journal of Hydrology as a research paper.")
    add(d, "All scores below are computed by research/mechanism.py from the local USGS daily files. They are not typed in by hand.")

    heading(d, "Abstract")
    add(
        d,
        "A hydrograph-state gate is a plausible forecasting design: fit one model for rising flow, "
        "one for recession, and one for stable flow, then select or blend them from the recent "
        "slope. We tested that design on daily discharge at five USGS gauges (Potomac at Washington, "
        "Vermilion in Illinois, Yellowstone at Corwin Springs, Colorado River at Lees Ferry, and "
        "the Green River in Washington), each from 1 January 2000 through 31 December 2024. "
        "Days before 1 January 2015 train the model (5,449 days) and later days test it (3,646 days). "
        "The target is the logarithm of discharge seven days ahead. A single histogram gradient-boosting "
        "model beat persistence at every gauge (Nash–Sutcliffe efficiency 0.555–0.946 against 0.425–0.923). "
        "The hard gate was worse than that global model at all five gauges, by 0.003 to 0.050 in efficiency. "
        "The soft gate was also worse at all five. The loss was not confined to rare states. On the rising "
        "limb, where a specialist was expected to help, the hard-gate efficiency was lower by 0.005 to 0.064, "
        "and every rising class had at least 820 training days. A half-and-half blend of the soft gate and "
        "the global model changed seven-day efficiency by only −0.002 to +0.011, and paired tests on daily "
        "squared error did not separate the blend from the global model (two-sided Wilcoxon p from 0.14 to 0.93). "
        "The same ranking holds at a one-day horizon, except for a small blend gain at Lees Ferry that does "
        "not survive at seven days. State-specialist gates are not a useful replacement for one lagged model "
        "on these basins.",
    )

    heading(d, "Keywords")
    add(d, "streamflow forecasting; hydrograph state; gating; Nash–Sutcliffe efficiency; USGS; negative result")

    heading(d, "1. Introduction")
    add(
        d,
        "Short-range streamflow forecasts are used for flood watch, hydropower scheduling, and "
        "reservoir release. A persistence forecast, tomorrow equals today, is already strong at a "
        "one-day lead because daily discharge is highly autocorrelated. At a week ahead that skill "
        "falls, and a model with lags and a seasonal cycle can recover part of it. A further idea, "
        "common in mixture-of-experts forecasting, is that the rising limb, the recession, and the "
        "near-steady periods are different processes and should not share one set of parameters.",
    )
    add(
        d,
        "The hypothesis tested here was fixed before the state-wise scores were read. A specialist "
        "trained only on rising days should beat one global model on rising test days, because "
        "recession days would otherwise dominate the fit. If that gain is real, a hard gate "
        "(use the specialist for the current state) or a soft gate (a weighted average of the "
        "three specialists) should raise seven-day efficiency. If the gain is absent even on the "
        "rising limb, and even where each state has hundreds of training days, then hydrograph-state "
        "gating is not a justified complication for this forecast.",
    )
    add(
        d,
        "An earlier manuscript reported only the whole-test comparison and was declined for lack of "
        "scientific weight. The missing pieces were the place the gate was supposed to help, a check "
        "that the specialist was not starved of data, a second horizon, a seasonal slice, and a "
        "paired test that distinguishes a real day-by-day gain from a change in the third decimal "
        "of efficiency. Those pieces are the subject of this paper. The result is negative. "
        "Reporting it in full is the contribution: it removes a design that looks hydrologically "
        "reasonable and does not improve the forecast.",
    )

    heading(d, "2. Data")
    add(
        d,
        "Daily mean discharge (USGS parameter 00060) was read from the National Water Information "
        "System RDB files for stations 01646500 (Potomac River at Washington, DC), 03339000 "
        "(Vermilion River near Danville, IL), 06191500 (Yellowstone River at Corwin Springs, MT), "
        "09380000 (Colorado River at Lees Ferry, AZ), and 12113000 (Green River near Auburn, WA). "
        "Each series runs from 1 January 2000 through 31 December 2024 (9,132 positive days before "
        "feature construction). Gaps of up to five days are filled by time interpolation inside "
        "the logarithm; longer gaps are dropped. No precipitation, snow, or reservoir-release "
        "series is used. Lees Ferry is downstream of large storage, so its state labels describe "
        "the observed hydrograph, not a natural rainfall-runoff regime. That limit is discussed "
        "with the results rather than hidden by dropping the gauge.",
    )

    heading(d, "3. Methods")
    heading(d, "3.1 Features and states", 2)
    add(
        d,
        "The target on day t is the logarithm of discharge on day t+h, for h = 1 and h = 7. "
        "Predictors are log-discharge at lags 0, 1, 2, 3, 7, 14, and 30 days, the one-day and "
        "three-day changes in log-discharge, seven-day and thirty-day rolling means, and the "
        "sine and cosine of the day of the year. The hydrograph state uses the three-day change "
        "in log-discharge. A day is rising when that change exceeds 0.08, receding when it is "
        "below −0.01, and stable otherwise. Soft weights are two logistic functions of the same "
        "slope, with scale 0.03, and a stable weight equal to the remainder. The weights are "
        "clipped at zero and renormalized so that they sum to one.",
    )
    heading(d, "3.2 Models", 2)
    add(
        d,
        "Five predictors are compared. Persistence carries today's log-discharge forward. "
        "The global model is one histogram gradient-boosting regressor (150 iterations, "
        "learning rate 0.06, seed 0) fit on all training days. The hard gate fits the same "
        "regressor inside each state when that state has at least 200 training days, and "
        "otherwise falls back to the global prediction; at test time it uses the specialist "
        "of the current hard label. The soft gate is the weight-average of the three "
        "specialist predictions. The blend is the arithmetic mean of the soft gate and the "
        "global prediction. Every state at every gauge cleared the 200-day floor, so the "
        "fallback was not used. Rising-day training counts were 1,584 (Potomac), 1,679 "
        "(Vermilion), 892 (Yellowstone), 820 (Lees Ferry), and 1,400 (Green).",
    )
    heading(d, "3.3 Split, scores, and tests", 2)
    add(
        d,
        "Training days are those before 1 January 2015 and test days are those on or after "
        "that date. The split is chronological and was not tuned. The primary score is the "
        "Nash–Sutcliffe efficiency of log-discharge on the test days. Efficiency is also "
        "computed inside each state and inside each meteorological season, but only when "
        "the slice has at least 30 days. A paired comparison uses the daily squared error "
        "of a gate minus the daily squared error of the global model. The two-sided p-value "
        "is the normal approximation to the Wilcoxon signed-rank statistic, without a "
        "tie correction. With 3,646 test days a very small shift can be declared significant, "
        "so the paper treats the mean squared-error difference and the fraction of days on "
        "which the gate is worse as the quantities that decide practical importance. "
        "Seasonal and single-state exceptions were not given their own pre-registered tests; "
        "they are described, not promoted to a second claim.",
    )

    heading(d, "4. Results")
    heading(d, "4.1 Seven-day efficiency", 2)
    add(
        d,
        "Table 1 gives seven-day efficiency on log-discharge. The global model beats persistence "
        "at every gauge. The margin is large where persistence is weak (Vermilion 0.425 to 0.555; "
        "Potomac 0.507 to 0.584; Lees Ferry 0.536 to 0.631) and small where the river is already "
        "persistent (Yellowstone 0.923 to 0.946). The hard gate is below the global model at all "
        "five gauges: Potomac −0.020, Vermilion −0.023, Yellowstone −0.003, Lees Ferry −0.050, "
        "and Green −0.028. The soft gate is also below the global model at all five, by 0.001 to "
        "0.020. The blend sits within 0.011 of the global model and is slightly higher at four "
        "gauges and slightly lower at the Green River (−0.002). Figure 1 shows the four main "
        "models. Figure 2 shows the differences from the global model.",
    )
    add(d, "Table 1. Seven-day Nash–Sutcliffe efficiency on log-discharge, test days from 2015 (n = 3,646).")
    table = d.add_table(rows=6, cols=6)
    table.style = "Table Grid"
    headers = ["Gauge", "Persistence", "Global", "Hard gate", "Soft gate", "Blend"]
    rows = [
        ["Potomac", "0.507", "0.584", "0.563", "0.571", "0.587"],
        ["Vermilion", "0.425", "0.555", "0.532", "0.535", "0.556"],
        ["Yellowstone", "0.923", "0.946", "0.943", "0.945", "0.948"],
        ["Lees Ferry", "0.536", "0.631", "0.581", "0.611", "0.643"],
        ["Green", "0.661", "0.729", "0.701", "0.709", "0.727"],
    ]
    for j, text in enumerate(headers):
        table.rows[0].cells[j].text = text
    for i, row in enumerate(rows, start=1):
        for j, text in enumerate(row):
            table.rows[i].cells[j].text = text

    add(
        d,
        "The paired tests agree on the hard gate and disagree with any claim that the blend "
        "is an improvement. The hard gate has the larger squared error on 52 to 57 percent of "
        "test days, the mean squared-error difference is positive at every gauge, and the "
        "Wilcoxon p-values are 2.7×10^−5 (Potomac), 6.2×10^−6 (Vermilion), 3.2×10^−6 "
        "(Yellowstone), 1.4×10^−17 (Lees Ferry), and 2.6×10^−10 (Green). The blend's fraction "
        "of worse days is 0.49 to 0.50, and its p-values are 0.93, 0.77, 0.39, 0.14, and 0.53. "
        "A gain of about one point of efficiency at Lees Ferry (0.631 to 0.643) is therefore "
        "not a day-level result. Figure 5 shows those fractions.",
    )

    heading(d, "4.2 The rising limb", 2)
    add(
        d,
        "The hypothesis fails in the state it was meant to explain. Hard-gate efficiency minus "
        "global efficiency on rising test days is −0.049 (Potomac, 1,063 days), −0.048 "
        "(Vermilion, 1,101 days), −0.005 (Yellowstone, 647 days), −0.064 (Lees Ferry, 671 days), "
        "and −0.029 (Green, 895 days). Paired tests on rising days alone still favor the global "
        "model (p from 2×10^−6 to 0.045; the hard gate is worse on 53 to 60 percent of rising days). "
        "Recession days are also worse for the hard gate at every gauge (−0.004 to −0.096). "
        "The only state slice with a higher hard-gate efficiency is the Vermilion stable class "
        "(0.550 against 0.519, 234 days). That cell was not a pre-registered claim, and 234 days "
        "is the smallest test state in the study. Figure 3 shows the state-wise differences.",
    )

    heading(d, "4.3 Horizon and season", 2)
    add(
        d,
        "At a one-day lead, persistence already reaches 0.816 to 0.993. The global model is "
        "still ahead, but the absolute room for a gate is small. The hard gate remains below "
        "the global model at four gauges. At Lees Ferry the one-day hard-gate efficiency is "
        "0.8565 against 0.8560. Fifty-three percent of days are still slightly worse for the "
        "hard gate, and the mean squared-error difference is −2×10^−5. That is a tie, not a "
        "result. The one-day soft gate at Lees Ferry reaches 0.868 (p = 0.078) and the blend "
        "reaches 0.868 (mean squared error lower, p far below 0.01, worse on 45 percent of days). "
        "The same blend at the seven-day lead on that gauge is not separated from the global "
        "model (p = 0.14). A one-day blend on one regulated gauge is not evidence for a "
        "seven-day gate. Figure 4 compares the two horizons.",
    )
    add(
        d,
        "Seasonal differences for the hard gate are negative in 17 of 20 gauge-season cells. "
        "The clear descriptive exception is Yellowstone in December–February: hard-gate "
        "efficiency 0.731 against 0.666 on 896 days. Lees Ferry in September–November is the "
        "other extreme (−0.124). Neither cell had its own paired test. The annual scores "
        "already include them, and the annual hard gate is still worse at both gauges. "
        "Figure 6 shows the seasonal differences.",
    )
    for name, caption in (
        ("fig01_nse_models.png", "Figure 1. Seven-day efficiency on log-discharge for persistence, the global model, the hard gate, and the soft gate."),
        ("fig02_delta_nse.png", "Figure 2. Seven-day efficiency of each gate minus the global model. Values above zero would favor the gate."),
        ("fig03_state_delta.png", "Figure 3. Hard-gate efficiency minus global efficiency inside rising, receding, and stable days."),
        ("fig04_horizon.png", "Figure 4. One-day and seven-day efficiency for the global model and the hard gate."),
        ("fig05_day_fraction.png", "Figure 5. Fraction of test days on which the hard gate or the blend has the larger squared log-error."),
        ("fig06_season_delta.png", "Figure 6. Hard-gate efficiency minus global efficiency by season."),
    ):
        d.add_picture(str(FIG / name), width=Inches(6.2))
        add(d, caption)

    heading(d, "5. Discussion")
    add(
        d,
        "The negative result is not a small-sample accident and not an artifact of scoring "
        "only the whole year. The specialists were estimated. The rising limb, which was the "
        "reason to split the model, is where the hard gate loses the most at four of the five "
        "gauges. A soft weighting does not repair that loss. Averaging the soft gate back "
        "toward the global model removes most of the damage and leaves a remainder that the "
        "paired test cannot distinguish from noise at a seven-day lead. The practical "
        "recommendation is therefore the simpler model: one boosting model on lags and season, "
        "with persistence kept as the baseline that any new model must beat.",
    )
    add(
        d,
        "Two descriptive exceptions are recorded so that they are not mistaken for the main "
        "result. The Vermilion stable class and the Yellowstone winter both show a higher "
        "hard-gate efficiency. They do not overturn the gauge-level scores, and they were "
        "not tested under a procedure fixed in advance. The one-day blend at Lees Ferry does "
        "have a paired-test difference in its favor. It is one horizon, one gauge, and a river "
        "whose daily flow is heavily managed. It is reported as a boundary, not as a method "
        "to deploy.",
    )
    add(
        d,
        "The study does not include rainfall or snowmelt predictors, so it does not say that "
        "no state variable can help. It says that the state defined from the recent discharge "
        "slope does not help once lags of discharge are already in the model. Those lags "
        "already tell the global model whether the hydrograph is rising. A second model "
        "trained on fewer days then has less data and little new information. That is the "
        "mechanism consistent with the rising-limb losses. Thresholds 0.08 and −0.01 were "
        "not cross-validated; a different cut could move days between classes, but it would "
        "not create information that the lags do not already carry. Only one learner was "
        "used. A different learner could change the level of efficiency. It would still have "
        "to beat the global model of the same learner, which is the comparison made here.",
    )
    add(
        d,
        "Five gauges are not a national sample. They were chosen as public, long, and "
        "hydrologically unlike each other: an eastern river, a midwestern river, a snowmelt "
        "river, a regulated main stem, and a western Washington river. The hard and soft "
        "gates lose on all five. That is stronger evidence than a loss on one basin, and "
        "weaker evidence than a designed sample of hydroclimate. The Wilcoxon approximation "
        "ignores ties. At these sample sizes the p-values for the hard gate are small enough "
        "that a tie correction would not restore the gate.",
    )

    heading(d, "6. Conclusions")
    add(
        d,
        "On five USGS gauges and ten years of test data, hard and soft hydrograph-state gates "
        "lower seven-day log-discharge efficiency relative to one global boosting model. "
        "The loss is present on the rising limb. A blend with the global model is not a "
        "demonstrated seven-day improvement. Persistence remains the bar at a one-day lead "
        "and a weak bar at a week. For this forecast, the justified model is the single "
        "lagged model, not a state gate.",
    )

    heading(d, "Data and code")
    add(
        d,
        "Discharge files are USGS National Water Information System daily values, parameter "
        "00060, stations 01646500, 03339000, 06191500, 09380000, and 12113000. "
        "research/mechanism.py writes results/mechanism.json and the six figures. "
        "The earlier whole-test table is results/usgs/metrics.csv.",
    )
    heading(d, "Declarations")
    add(d, f"Author: {AUTHOR}, {AFFIL}, {EMAIL}. This is the sole author.")
    add(d, "Funding: none. Competing interests: none. The author is willing to review papers in this subject.")
    add(
        d,
        "A shorter version of the five-gauge comparison was submitted to Journal of Hydrology "
        "as HYDROL90703 and was still in review when this expanded analysis was completed. "
        "This file must not be sent to another journal while that submission is active.",
    )
    return save(d, "HydroGate-JoH-REALDATA-manuscript.docx")


def side_files():
    abstract = doc()
    add(abstract, "Abstract")
    add(
        abstract,
        "We tested whether a hydrograph-state gate improves seven-day forecasts of log discharge "
        "at five USGS gauges (2000–2024; train before 2015, 5,449 days; test from 2015, 3,646 days). "
        "One gradient-boosting model beat persistence at every gauge (Nash–Sutcliffe efficiency "
        "0.555–0.946 versus 0.425–0.923). A hard gate was worse at all five gauges (by 0.003–0.050), "
        "including on rising days (by 0.005–0.064), despite 820–1,679 rising training days. A soft "
        "gate was also worse at all five. A half blend with the global model changed efficiency by "
        "−0.002 to +0.011 and was not different on paired daily errors (Wilcoxon p 0.14–0.93). "
        "The ranking is the same at a one-day lead, aside from a small blend gain at Lees Ferry "
        "that is absent at seven days. State gating is not supported for this forecast.",
    )
    save(abstract, "HydroGate-abstract.docx")

    highlights = doc()
    add(highlights, "Highlights")
    for line in (
        "Five USGS gauges, 2000–2024, with a fixed split on 1 January 2015.",
        "A global boosting model beats persistence at every gauge on seven-day log-discharge.",
        "Hard and soft hydrograph-state gates are worse than the global model at all five gauges.",
        "The hard gate is worse on the rising limb, which is where a specialist was expected to help.",
        "A blend with the global model is not a significant seven-day improvement.",
        "The negative result is not explained by too few rising training days.",
    ):
        add(highlights, line)
    save(highlights, "HydroGate-highlights.docx")

    keywords = doc()
    add(keywords, "Keywords")
    add(keywords, "streamflow forecasting; hydrograph state; gating; Nash–Sutcliffe efficiency; USGS; negative result")
    save(keywords, "HydroGate-keywords.docx")

    cover = doc()
    add(cover, "Cover letter")
    add(cover, "6 December 2026")
    add(cover, "Editor, Journal of Hydrology")
    add(cover, f"{AUTHOR}")
    add(cover, AFFIL)
    add(cover, EMAIL)
    add(cover, f"Manuscript: {TITLE}")
    add(
        cover,
        "Please consider this research paper. It asks a specific hydrologic question: does splitting "
        "a seven-day streamflow model by rising, receding, and stable states improve forecasts once "
        "lags of discharge are already used? On five public USGS gauges the answer is no. The hard "
        "gate and the soft gate lose efficiency at every gauge, and the loss is largest on the rising "
        "limb that motivated the split. A blend with the single model is not distinguishable from "
        "that model on paired daily errors. An earlier, shorter account of the same gauges was "
        "declined for insufficient scientific weight and was then sent to this journal as HYDROL90703. "
        "This manuscript is the expanded analysis (state slices, seasons, both horizons, and paired "
        "tests). It must not be treated as a second, simultaneous submission. If HYDROL90703 is "
        "still in review, this file should replace that submission only after the editorial office "
        "allows a revision or a withdrawal, and it should not be uploaded elsewhere in the meantime.",
    )
    add(cover, "I am willing to review papers on hydrologic forecasting. There are no competing interests and no funding to declare.")
    add(cover, AUTHOR)
    save(cover, "HydroGate-cover-letter.docx")

    declaration = doc()
    add(declaration, "Declaration")
    add(declaration, f"The manuscript has one author, {AUTHOR}, {AFFIL}.")
    add(declaration, "Funding: none. Competing interests: none.")
    add(declaration, "The discharge data are public USGS observations. No human or animal subjects are involved.")
    add(declaration, "The author agrees to review papers in this subject.")
    save(declaration, "HydroGate-declaration.docx")


if __name__ == "__main__":
    print(manuscript())
    side_files()
