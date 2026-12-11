"""Generate the OtoNova world: parts catalogue, dealer network, demand and catalogue events.

Everything is synthetic, but the demand is shaped like real spare-parts demand:
mostly zeros, heavy-tailed rates, seasonality, trends, supersessions and campaign spikes.
Because the generator knows the true future demand, every policy can be evaluated exactly.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import SimConfig

CITIES = (
    "İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Adana", "Konya", "Gaziantep", "Kayseri",
    "Mersin", "Eskişehir", "Samsun", "Trabzon", "Denizli", "Diyarbakır", "Kocaeli", "Sakarya",
    "Tekirdağ", "Muğla", "Malatya", "Erzurum", "Manisa", "Aydın", "Balıkesir", "Hatay",
    "Van", "Şanlıurfa", "Sivas", "Edirne", "Çanakkale",
)
MODELS = ("Nova S", "Nova X", "Terra", "Urban", "Vento")


@dataclass
class World:
    config: SimConfig
    parts: pd.DataFrame          # one row per part (index = part_idx)
    dealers: pd.DataFrame        # one row per dealer (index = dealer_idx)
    lines: pd.DataFrame          # one row per customer order line: week, part_idx, dealer_idx, qty, is_vor
    notices: pd.DataFrame        # technical notices (campaigns + distractors) with ground truth
    supersessions: pd.DataFrame  # old_idx -> new_idx from a given week
    expected_units: np.ndarray   # true expected units per week [W, P, D] (for warm-up and oracle checks)

    @property
    def n_parts(self) -> int:
        return len(self.parts)

    @property
    def n_dealers(self) -> int:
        return len(self.dealers)

    def demand_cube(self) -> np.ndarray:
        """Requested units per week, part and dealer [W, P, D]."""
        cube = np.zeros((self.config.n_weeks, self.n_parts, self.n_dealers), dtype=np.int32)
        np.add.at(cube, (self.lines.week.values, self.lines.part_idx.values, self.lines.dealer_idx.values),
                  self.lines.qty.values)
        return cube

    def save(self, folder: str | Path) -> None:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.parts.to_parquet(folder / "parts.parquet")
        self.dealers.to_parquet(folder / "dealers.parquet")
        self.lines.to_parquet(folder / "order_lines.parquet")
        self.notices.to_parquet(folder / "notices.parquet")
        self.supersessions.to_parquet(folder / "supersessions.parquet")


def generate_world(cfg: SimConfig) -> World:
    rng = np.random.default_rng(cfg.seed)
    W, D = cfg.n_weeks, cfg.n_dealers
    cats = cfg.categories

    # ---------- parts catalogue ----------
    shares = np.array([c.share for c in cats])
    cat_idx = rng.choice(len(cats), size=cfg.n_parts, p=shares / shares.sum())
    base_rate = np.array([cats[c].rate_median for c in cat_idx]) * rng.lognormal(0, cfg.rate_sigma, cfg.n_parts)
    unit_cost = np.array([cats[c].cost_median for c in cat_idx]) * rng.lognormal(0, cfg.cost_sigma, cfg.n_parts)
    trend = rng.normal(0, cfg.trend_sd_per_year, cfg.n_parts)
    component = [rng.choice(cats[c].components) for c in cat_idx]
    model = rng.choice(MODELS, cfg.n_parts)

    # Supersessions: an old part number is replaced by a new one from week `t`.
    old_idx = rng.choice(cfg.n_parts, size=cfg.n_supersessions, replace=False)
    sup_week = rng.integers(20, W - 10, size=cfg.n_supersessions)
    new_idx = np.arange(cfg.n_parts, cfg.n_parts + cfg.n_supersessions)
    cat_idx = np.concatenate([cat_idx, cat_idx[old_idx]])
    base_rate = np.concatenate([base_rate, base_rate[old_idx]])
    unit_cost = np.concatenate([unit_cost, unit_cost[old_idx] * rng.uniform(1.0, 1.15, cfg.n_supersessions)])
    trend = np.concatenate([trend, trend[old_idx]])
    component += [component[i] for i in old_idx]
    model = np.concatenate([model, model[old_idx]])
    P = len(cat_idx)

    lead = rng.integers(cfg.supplier_lead_min, cfg.supplier_lead_max + 1, P)
    parts = pd.DataFrame({
        "part_id": [f"ON-{100000 + i}" for i in range(P)],
        "category": [cats[c].name for c in cat_idx],
        "component": component,
        "vehicle_model": model,
        "description": [f"{m} {comp}" for m, comp in zip(model, component)],
        "unit_cost": unit_cost.round(2),
        "unit_price": (unit_cost / (1 - cfg.gross_margin)).round(2),
        "supplier_lead_weeks": lead,
        "supersedes": [None] * cfg.n_parts + [f"ON-{100000 + i}" for i in old_idx],
    })
    parts.index.name = "part_idx"

    # ---------- dealer network ----------
    size = rng.lognormal(0, 0.6, D)
    weight = size / size.sum()
    dealers = pd.DataFrame({
        "dealer_id": [f"D{d + 1:02d}" for d in range(D)],
        "city": [CITIES[d % len(CITIES)] for d in range(D)],
        "size_weight": weight.round(4),
    })
    dealers.index.name = "dealer_idx"

    # ---------- expected demand lines [W, P, D] ----------
    weeks = np.arange(W)
    t_years = (weeks - cfg.test_start) / 52.0
    amp = np.array([cats[c].season_amp for c in cat_idx])
    peak = np.array([cats[c].season_peak_week for c in cat_idx])
    season = 1 + amp[None, :] * np.cos(2 * np.pi * (weeks[:, None] - peak[None, :]) / 52)      # [W, P]
    trend_m = np.exp(trend[None, :] * t_years[:, None])                                         # [W, P]
    lifecycle = np.ones((W, P))
    for o, n, t in zip(old_idx, new_idx, sup_week):
        lifecycle[t:, o] = 0.0
        lifecycle[t:t + 6, o] = 0.15          # a few old-number orders after the switch
        lifecycle[:t, n] = 0.0
    line_rate = (base_rate[None, :] * season * trend_m * lifecycle)[:, :, None] * weight[None, None, :]

    # Campaigns / recalls: extra demand lines (qty 1) over several weeks.
    eligible = np.where(np.isin(cat_idx, [1, 2, 5, 6, 7]) & (np.arange(P) < cfg.n_parts))[0]
    camp_parts = rng.choice(eligible, size=cfg.n_campaigns, replace=False)
    n_hist = cfg.n_campaigns_in_history
    starts = np.concatenate([
        rng.integers(min(30, cfg.test_start // 4), cfg.test_start - 16, n_hist),
        rng.integers(cfg.test_start + min(6, cfg.weeks_test // 6), W - min(14, cfg.weeks_test // 3),
                     cfg.n_campaigns - n_hist),
    ])
    camp_rate = np.zeros((W, P, D))
    notice_rows = []
    for k, (p, s) in enumerate(zip(camp_parts, starts)):
        dur = int(rng.integers(6, 13))
        vehicles = int(rng.integers(150, 900))
        per_week = vehicles / dur
        camp_rate[s:s + dur, p, :] += per_week * weight[None, :]
        notice_week = int(s - rng.integers(3, 7))
        notice_rows.append(dict(
            notice_id=f"TSB-{2024 + notice_week // 52}-{k + 1:03d}", notice_week=notice_week,
            affects_demand=True, part_id=parts.part_id[p], start_week=int(s), end_week=int(s + dur - 1),
            affected_vehicles=vehicles,
            text=_campaign_text(rng, parts.loc[p], notice_week, int(s), dur, vehicles),
        ))
    for k in range(cfg.n_distractor_notices):
        p = int(rng.choice(eligible))
        nw = int(rng.integers(10, W - 4))
        notice_rows.append(dict(
            notice_id=f"INF-{2024 + nw // 52}-{k + 1:03d}", notice_week=nw, affects_demand=False,
            part_id=None, start_week=None, end_week=None, affected_vehicles=None,
            text=_distractor_text(rng, parts.loc[p], nw),
        ))
    notices = pd.DataFrame(notice_rows).sort_values("notice_week").reset_index(drop=True)

    # ---------- sample order lines ----------
    n_regular = rng.poisson(line_rate)
    n_campaign = rng.poisson(camp_rate)
    qty_mean = np.array([cats[c].qty_mean for c in cat_idx])
    vor_prob = np.array([cats[c].vor_prob for c in cat_idx])

    w_r, p_r, d_r = np.nonzero(n_regular)
    reps = n_regular[w_r, p_r, d_r]
    w_r, p_r, d_r = (np.repeat(a, reps) for a in (w_r, p_r, d_r))
    qty_r = rng.geometric(1 / qty_mean[p_r])
    w_c, p_c, d_c = np.nonzero(n_campaign)
    reps = n_campaign[w_c, p_c, d_c]
    w_c, p_c, d_c = (np.repeat(a, reps) for a in (w_c, p_c, d_c))

    lines = pd.DataFrame({
        "week": np.concatenate([w_r, w_c]).astype(np.int32),
        "part_idx": np.concatenate([p_r, p_c]).astype(np.int32),
        "dealer_idx": np.concatenate([d_r, d_c]).astype(np.int32),
        "qty": np.concatenate([qty_r, np.ones(len(w_c), dtype=np.int64)]).astype(np.int32),
        "is_campaign": np.concatenate([np.zeros(len(w_r), bool), np.ones(len(w_c), bool)]),
    })
    lines["is_vor"] = rng.random(len(lines)) < vor_prob[lines.part_idx.values]
    lines = lines.sample(frac=1.0, random_state=cfg.seed).sort_values("week", kind="stable").reset_index(drop=True)

    expected_units = (line_rate * qty_mean[None, :, None] + camp_rate).astype(np.float32)
    supersessions = pd.DataFrame({"old_idx": old_idx, "new_idx": new_idx, "week": sup_week})
    return World(cfg, parts, dealers, lines, notices, supersessions, expected_units)


def _campaign_text(rng, part, notice_week, start, dur, vehicles) -> str:
    templates = [
        "OtoNova Teknik Servis Bülteni\nTarih: Hafta {nw}\nKonu: {model} modellerinde {comp} için servis kampanyası\n"
        "Etkilenen parça: {pid} ({desc})\nTahmini etkilenen araç sayısı: {veh}\n"
        "Kampanya başlangıcı: Hafta {start}, süre yaklaşık {dur} hafta.\n"
        "Yetkili servislerin ilgili araç sahiplerini randevuya çağırması beklenmektedir.",
        "GERİ ÇAĞIRMA DUYURUSU (Hafta {nw})\n{model} araçlarında {comp} parçasında üretim kaynaklı bir sorun tespit edilmiştir. "
        "Yaklaşık {veh} aracın {pid} numaralı parçasının ücretsiz değiştirilmesi gerekmektedir. "
        "Değişimler Hafta {start} itibarıyla başlayacak ve yaklaşık {dur} hafta sürecektir.",
        "Servis kampanyası bilgilendirmesi - Hafta {nw}\nKampanya kapsamında {veh} adet {model} aracında "
        "{desc} (parça no: {pid}) kontrol edilip değiştirilecektir. Planlanan başlangıç: Hafta {start}. "
        "Tahmini süre: {dur} hafta. Lütfen stok planlamanızı buna göre yapınız.",
    ]
    t = templates[int(rng.integers(len(templates)))]
    return t.format(nw=notice_week, model=part.vehicle_model, comp=part.component.lower(), pid=part.part_id,
                    desc=part.description, veh=vehicles, start=start, dur=dur)


def _distractor_text(rng, part, notice_week) -> str:
    templates = [
        "Teknik Bilgilendirme (Hafta {nw})\n{model} modellerinde {comp} ile ilgili müşteri şikayetlerinde "
        "öncelikle yazılım güncellemesi yapılmalıdır. Parça değişimi gerekmemektedir.",
        "Duyuru - Hafta {nw}\n{pid} numaralı {desc} parçasının ambalaj tasarımı değişmiştir. "
        "Parça numarası, fiyat ve teknik özellikler aynıdır.",
        "Eğitim duyurusu (Hafta {nw}): {model} {comp} arıza teşhisi için servis teknisyenlerine yönelik "
        "çevrimiçi eğitim düzenlenecektir.",
    ]
    t = templates[int(rng.integers(len(templates)))]
    return t.format(nw=notice_week, model=part.vehicle_model, comp=part.component.lower(),
                    pid=part.part_id, desc=part.description)
