"""Configuration of the OtoNova digital twin (a fictional automotive parts distributor)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Category:
    """A spare-parts category and the statistical shape of its demand."""

    name: str
    share: float             # share of the part catalogue
    cost_median: float       # unit cost in TRY (median of a log-normal)
    rate_median: float       # network order lines per week for the median part
                             # (calibrated so the demand profile is close to the real carparts data)
    qty_mean: float          # mean quantity per order line
    season_amp: float        # seasonal amplitude (0 = no seasonality)
    season_peak_week: int    # week of the year with peak demand
    vor_prob: float          # chance that a customer's car waits for the part (vehicle off road)
    components: tuple[str, ...] = ()


DEFAULT_CATEGORIES: tuple[Category, ...] = (
    Category("Filters & service", 0.14, 180, 0.28, 2.5, 0.05, 14, 0.02,
             ("Yağ filtresi", "Hava filtresi", "Polen filtresi", "Yakıt filtresi", "Buji")),
    Category("Brakes", 0.10, 900, 0.105, 1.8, 0.00, 0, 0.30,
             ("Ön fren balatası", "Arka fren balatası", "Ön fren diski", "Arka fren diski", "Fren kaliperi")),
    Category("Batteries & electrical", 0.12, 1500, 0.0525, 1.2, 0.35, 3, 0.45,
             ("Akü", "Marş motoru", "Alternatör", "Sensör", "Kontrol ünitesi")),
    Category("Climate", 0.06, 2800, 0.028, 1.1, 0.45, 29, 0.15,
             ("Klima kompresörü", "Kondenser", "Kalorifer radyatörü", "Klima fanı")),
    Category("Wipers & lighting", 0.08, 350, 0.0875, 1.6, 0.25, 47, 0.05,
             ("Silecek süpürgesi", "Far ampulü", "Stop lambası", "Sis farı")),
    Category("Suspension & steering", 0.12, 1800, 0.035, 1.5, 0.00, 0, 0.35,
             ("Amortisör", "Rotil", "Salıncak", "Direksiyon kutusu", "Z rot")),
    Category("Engine", 0.14, 5000, 0.014, 1.2, 0.00, 0, 0.65,
             ("Triger seti", "Su pompası", "Turbo", "Enjektör", "Conta seti")),
    Category("Body & glass", 0.18, 4000, 0.0175, 1.1, 0.00, 0, 0.40,
             ("Ön tampon", "Ön cam", "Yan ayna", "Kaput", "Çamurluk")),
    Category("Transmission", 0.06, 11000, 0.00525, 1.0, 0.00, 0, 0.75,
             ("Debriyaj seti", "Volan", "Şanzıman mekatronik ünitesi", "Aks")),
)


@dataclass(frozen=True)
class SimConfig:
    seed: int = 42
    n_parts: int = 2000
    n_dealers: int = 30
    weeks_history: int = 104          # 2 years of history the policies can learn from
    weeks_test: int = 52              # 1 year on which KPIs are measured

    categories: tuple[Category, ...] = DEFAULT_CATEGORIES
    rate_sigma: float = 1.4           # spread of demand rates between parts (log-normal sigma)
    cost_sigma: float = 0.6
    trend_sd_per_year: float = 0.20   # parts grow or decline with the vehicle parc

    # Lead times
    dealer_lead_weeks: int = 1        # central warehouse -> dealer
    supplier_lead_min: int = 2        # manufacturer -> central warehouse (weeks)
    supplier_lead_max: int = 10
    supplier_lead_cv: float = 0.25

    # Catalogue events
    n_supersessions: int = 60
    n_campaigns: int = 10             # recalls / service campaigns that create demand spikes
    n_campaigns_in_history: int = 3
    n_distractor_notices: int = 8     # notices that do NOT change parts demand

    # Economics (assumptions, see docs/03-business-case-and-kpis.md)
    gross_margin: float = 0.30
    carrying_cost_rate: float = 0.25  # per year, share of inventory value
    emergency_premium: float = 1500.0 # TRY per emergency order line
    lost_share: float = 0.30          # share of unfilled non-VOR lines that are lost

    @property
    def n_weeks(self) -> int:
        return self.weeks_history + self.weeks_test

    @property
    def test_start(self) -> int:
        return self.weeks_history


def small_config(**overrides) -> SimConfig:
    base = dict(n_parts=60, n_dealers=5, weeks_history=40, weeks_test=12,
                n_supersessions=4, n_campaigns=2, n_campaigns_in_history=1, n_distractor_notices=1)
    base.update(overrides)
    return SimConfig(**base)
