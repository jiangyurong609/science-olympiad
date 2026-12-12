"""Pure hydrology formulas behind every computed number in the course.

One place, no randomness, no drawing. A lesson module computes its answer by calling these; a
test calls the SAME function from the stored `computed` record and compares, and
`tests/test_fw_course.py` pins each function to a value worked by hand. Conventions are the ones
the original Dynamic Planet tests pin, so the course and the practice tests never disagree:

  * recurrence interval  T = (n + 1) / m   (n years of record, m = rank, 1 = largest)
  * hydraulic gradient   i = (h1 - h2) / L (difference in HYDRAULIC HEAD over straight-line distance)
  * storage change       dS = P - ET - Q   (all terms in the same units over the same period)
  * sinuosity            = channel length / straight-line valley length
  * lag time             = time from the peak of rainfall to the peak of discharge
  * residence time       = volume stored / flux through it
"""
from __future__ import annotations

import math
from typing import Callable

DERIVE: dict[str, Callable] = {}


def derive(kind: str):
    def wrap(fn):
        if kind in DERIVE:
            raise ValueError(f"duplicate derive kind {kind}")
        DERIVE[kind] = fn
        return fn
    return wrap


# ------------------------------------------------------------------ cycle and budgets
@derive("residence_time")
def residence_time(storage: float, flux: float) -> float:
    """Average time a unit of water spends in a reservoir: storage / throughflow (same units)."""
    return storage / flux


@derive("storage_change")
def storage_change(P: float, ET: float, Q: float, dGW: float = 0) -> float:
    """dS = P - ET - Q (- net groundwater export); positive means the basin gained water."""
    return P - ET - Q - dGW


@derive("runoff_ratio")
def runoff_ratio(Q: float, P: float) -> float:
    return Q / P


@derive("lake_level_change")
def lake_level_change(inflow: float, outflow: float, precip: float, evap: float, area: float) -> float:
    """Change in lake depth over a period: (inflow - outflow + (precip - evap) * area) / area.

    inflow/outflow are volumes (m^3), precip/evap are depths (m), area is m^2 -> metres.
    """
    return (inflow - outflow) / area + (precip - evap)


@derive("evap_fraction")
def evap_fraction(ET: float, P: float) -> float:
    return ET / P


# ------------------------------------------------------------------ drainage basins
def strahler_orders(children: dict[str, list[str]]) -> dict[str, int]:
    """Strahler order of every node of a rooted stream tree.

    `children[node]` lists the upstream segments that join at the top of `node`. A leaf is a
    first-order stream. Where two or more streams of the SAME highest order meet the order
    rises by one; otherwise the downstream segment keeps the highest order.
    """
    orders: dict[str, int] = {}

    def go(node: str) -> int:
        kids = [go(c) for c in children.get(node, [])]
        if not kids:
            orders[node] = 1
        else:
            top = max(kids)
            orders[node] = top + 1 if kids.count(top) >= 2 else top
        return orders[node]

    roots = set(children) - {c for kids in children.values() for c in kids}
    leaves = {c for kids in children.values() for c in kids if c not in children}
    for r in sorted(roots):
        go(r)
    for lf in sorted(leaves):
        orders.setdefault(lf, 1)
    return orders


@derive("strahler_outlet_order")
def strahler_outlet_order(children: dict, outlet: str) -> int:
    return strahler_orders(children)[outlet]


@derive("bifurcation_ratio")
def bifurcation_ratio(n_lower: int, n_higher: int) -> float:
    """Rb = number of streams of one order / number of the next higher order."""
    return n_lower / n_higher


@derive("drainage_density")
def drainage_density(total_stream_length: float, basin_area: float) -> float:
    """Dd = total channel length / basin area (km/km^2 when length in km, area in km^2)."""
    return total_stream_length / basin_area


@derive("basin_relief")
def basin_relief(max_elev: float, min_elev: float) -> float:
    return max_elev - min_elev


@derive("relief_ratio")
def relief_ratio(relief: float, basin_length: float) -> float:
    return relief / basin_length


@derive("map_distance")
def map_distance(map_cm: float, scale_denominator: float) -> float:
    """Ground distance in km from a map measurement in cm on a 1:scale_denominator map."""
    return map_cm * scale_denominator / 100000.0


@derive("gradient_per_km")
def gradient_per_km(elev_a: float, elev_b: float, distance_km: float) -> float:
    """Rise over run in metres per kilometre."""
    return (elev_a - elev_b) / distance_km


# ------------------------------------------------------------------ streamflow
@derive("discharge")
def discharge(area: float, velocity: float) -> float:
    """Q = A * v."""
    return area * velocity


@derive("channel_area")
def channel_area(width: float, mean_depth: float) -> float:
    return width * mean_depth


@derive("velocity_from_q")
def velocity_from_q(Q: float, area: float) -> float:
    return Q / area


@derive("hydraulic_radius")
def hydraulic_radius(area: float, wetted_perimeter: float) -> float:
    return area / wetted_perimeter


@derive("rect_wetted_perimeter")
def rect_wetted_perimeter(width: float, depth: float) -> float:
    return width + 2.0 * depth


@derive("manning_velocity_si")
def manning_velocity_si(n: float, R: float, S: float) -> float:
    """Manning, SI: v = (1/n) R^(2/3) S^(1/2), R in m, S in m/m, v in m/s."""
    return (1.0 / n) * R ** (2.0 / 3.0) * math.sqrt(S)


@derive("sinuosity")
def sinuosity(channel_length: float, valley_length: float) -> float:
    return channel_length / valley_length


@derive("lag_time")
def lag_time(t_peak_rain: float, t_peak_flow: float) -> float:
    return t_peak_flow - t_peak_rain


@derive("recurrence_interval")
def recurrence_interval(n_years: int, rank: int) -> float:
    """Weibull plotting position: T = (n + 1) / m, m = 1 for the largest flow on record."""
    return (n_years + 1) / rank


@derive("exceedance_probability")
def exceedance_probability(T: float) -> float:
    return 1.0 / T


@derive("prob_at_least_one")
def prob_at_least_one(T: float, years: int) -> float:
    """Chance of at least one T-year flood in `years` years: 1 - (1 - 1/T)^years."""
    return 1.0 - (1.0 - 1.0 / T) ** years


@derive("unit_convert_cfs_to_m3s")
def cfs_to_m3s(cfs: float) -> float:
    return cfs * 0.028316846592


# ------------------------------------------------------------------ sediment
# ------------------------------------------------------------------ groundwater
@derive("porosity")
def porosity(void_volume: float, total_volume: float) -> float:
    """n = Vv / Vt (as a fraction)."""
    return void_volume / total_volume


@derive("hydraulic_head")
def hydraulic_head(elevation_head: float, pressure_head: float) -> float:
    """h = z + p/(rho g): elevation of the measuring point plus the height of water above it."""
    return elevation_head + pressure_head


@derive("hydraulic_gradient")
def hydraulic_gradient(h_high: float, h_low: float, distance: float) -> float:
    """i = (h1 - h2) / L, using HYDRAULIC HEAD (not pressure) and straight-line distance."""
    return (h_high - h_low) / distance


@derive("darcy_flux")
def darcy_flux(K: float, i: float) -> float:
    """q = K * i, the specific discharge (volume per area per time)."""
    return K * i


@derive("darcy_discharge")
def darcy_discharge(K: float, i: float, area: float) -> float:
    """Q = K * i * A."""
    return K * i * area


@derive("seepage_velocity")
def seepage_velocity(K: float, i: float, n: float) -> float:
    """Average linear (seepage) velocity v = K i / n_e."""
    return K * i / n


# ------------------------------------------------------------------ lakes
@derive("water_density_kgm3")
def water_density_kgm3(T_c: float) -> float:
    """Density of pure water (kg/m^3) from the Kell/Tanaka-style polynomial, good 0-40 C."""
    return (999.83952 + 16.945176 * T_c - 7.9870401e-3 * T_c ** 2 - 46.170461e-6 * T_c ** 3
            + 105.56302e-9 * T_c ** 4 - 280.54253e-12 * T_c ** 5) / (1 + 16.879850e-3 * T_c)


@derive("thermocline_depth")
def thermocline_depth(depths: list, temps: list) -> float:
    """Depth at the steepest temperature drop between adjacent readings (midpoint of that interval)."""
    best, at = 0.0, None
    for i in range(len(depths) - 1):
        slope = (temps[i] - temps[i + 1]) / (depths[i + 1] - depths[i])
        if slope > best + 1e-12:
            best, at = slope, (depths[i] + depths[i + 1]) / 2.0
    if at is None:
        raise ValueError("no temperature drop")
    return at


# ------------------------------------------------------------------ pollution and quality
@derive("percent_change")
def percent_change(old: float, new: float) -> float:
    return (new - old) / old * 100.0


@derive("mass_load")
def mass_load(concentration_mg_l: float, discharge_m3s: float) -> float:
    """Load in kg/day = C (mg/L) * Q (m^3/s) * 86.4."""
    return concentration_mg_l * discharge_m3s * 86.4


@derive("dilution_mix")
def dilution_mix(c1: float, q1: float, c2: float, q2: float) -> float:
    """Flow-weighted concentration of two streams after mixing."""
    return (c1 * q1 + c2 * q2) / (q1 + q2)
