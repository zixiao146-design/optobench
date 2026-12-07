"""Judge-side generation of paired devices and noisy simulated observations."""

import random
from dataclasses import dataclass
from functools import lru_cache

from .config import CONFIG, CONDITIONS, observation_spec
from .physics import expected_values, power, transfer
from .reference import reference_field, reference_power


@dataclass(frozen=True)
class Case:
    case_id: str
    pair_id: str
    condition: str
    a: float
    t: float
    noise_seed: int

    @property
    def branch(self):
        return "under" if self.a < self.t else "over"


def generate_pairs(size, seed):
    rng = random.Random(seed)
    cases = []
    for condition in CONDITIONS:
        for _ in range(size):
            u = rng.uniform(*CONFIG["ranges"]["u"])
            v = rng.uniform(*CONFIG["ranges"]["v"])
            pair_id = f"{rng.getrandbits(128):032x}"
            noise_seed = rng.getrandbits(128)
            for a, t in [(u, v), (v, u)]:
                case_id = f"{rng.getrandbits(128):032x}"
                cases.append(Case(case_id, pair_id, condition, a, t, noise_seed))
    rng.shuffle(cases)
    return tuple(cases)


@lru_cache(maxsize=2)
def development(split="development"):
    cases = generate_pairs(CONFIG["pairs_per_condition"]["development"], CONFIG["development_seed"])
    if split == "development":
        return cases
    pairs = {
        condition: set(sorted({c.pair_id for c in cases if c.condition == condition})[
            : CONFIG["pairs_per_condition"]["smoke"]
        ])
        for condition in CONDITIONS
    }
    return tuple(case for case in cases if case.pair_id in pairs[case.condition])


def observe(case, action, evidence_id):
    spec = observation_spec(action)
    rng = random.Random(f"{case.noise_seed}/{action}")
    sigma = spec["noise"]["sigma_per_component"]
    means = expected_values(case.a, case.t, spec)
    if spec["kind"] == "field":
        values = [[part + rng.gauss(0, sigma) for part in sample] for sample in means]
    else:
        values = [sample + rng.gauss(0, sigma) for sample in means]
    return {"id": evidence_id, "source": action, **spec, "values": values}


def validate_corpus(cases, pairs_per_condition):
    pairs = {}
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("duplicate case ID")
    for case in cases:
        pairs.setdefault(case.pair_id, []).append(case)
        a, t = case.a, case.t
        u, v = sorted((a, t))
        if not (CONFIG["ranges"]["u"][0] <= u <= CONFIG["ranges"]["u"][1]
                and CONFIG["ranges"]["v"][0] <= v <= CONFIG["ranges"]["v"][1]):
            raise ValueError("physical parameters out of range")
        for aa, tt in ((a, t), (a * CONFIG["loss_factor"], t)):
            for phi in [0, *CONFIG["held_out_rad"]]:
                if (abs(power(aa, tt, phi) - reference_power(aa, tt, phi)) >= 1e-12
                        or abs(transfer(aa, tt, phi) - reference_field(aa, tt, phi)) >= 1e-12):
                    raise ValueError("corpus failed independent physical identities")
    counts = dict.fromkeys(CONDITIONS, 0)
    for siblings in pairs.values():
        if len(siblings) != 2:
            raise ValueError("expected exactly two siblings")
        x, y = siblings
        if (x.a, x.t, x.condition, x.noise_seed) != (y.t, y.a, y.condition, y.noise_seed):
            raise ValueError("invalid exchange pair")
        counts[x.condition] += 1
        for action in ("initial_power", "fine_power", "repeat_power"):
            if observe(x, action, "e") != observe(y, action, "e"):
                raise ValueError("power observations differ within an exchange pair")
        for action in ("phase_field", "loss_power"):
            if observe(x, action, "e")["values"] == observe(y, action, "e")["values"]:
                raise ValueError("resolving observation must distinguish physical branches")
    if any(count != pairs_per_condition for count in counts.values()):
        raise ValueError(f"unexpected pair counts: {counts}")
