"""Power-only profile fit plus a two-branch likelihood for resolving readings."""

import math
from dataclasses import dataclass

from .config import BRANCHES, RESOLVING_ACTIONS
from .physics import expected_values


def coefficients(product, depth):
    difference = (1 - product) * math.sqrt(max(0.0, 1 - depth))
    total = math.sqrt(difference ** 2 + 4 * product)
    return (total - difference) / 2, (total + difference) / 2


def branch_coefficients(product, depth, branch):
    low, high = coefficients(product, depth)
    return (low, high) if branch == "under" else (high, low)


@dataclass(frozen=True)
class Fit:
    product: float
    depth: float
    covariance: tuple

    def parameters(self, branch):
        return branch_coefficients(self.product, self.depth, branch)


def fit_power(observations, model):
    samples = []
    for obs in observations:
        if obs["kind"] == "power" and obs["state"] == "original":
            weight = obs["noise"]["sigma_per_component"] ** -2
            samples.extend(
                (4 * math.sin(phi / 2) ** 2, 1 - value, weight)
                for phi, value in zip(obs["phi_rad"], obs["values"], strict=True)
            )

    def profile(product):
        width = (1 - product) ** 2
        shapes = [(width / (width + product * x), y, w) for x, y, w in samples]
        cross = sum(shape * y * w for shape, y, w in shapes)
        norm = sum(shape * shape * w for shape, _, w in shapes)
        depth = max(0.0, min(1.0, cross / norm))
        return sum(w * (y - shape * depth) ** 2 for shape, y, w in shapes), depth

    u, v = model["smaller_coefficient_range"], model["larger_coefficient_range"]
    low, high = u[0] * v[0], u[1] * v[1]
    endpoints = low, high
    ratio = (math.sqrt(5) - 1) / 2
    x, y = high - ratio * (high - low), low + ratio * (high - low)
    at_x, at_y = profile(x), profile(y)
    for _ in range(34):
        if at_x[0] < at_y[0]:
            high, y, at_y = y, x, at_x
            x = high - ratio * (high - low)
            at_x = profile(x)
        else:
            low, x, at_x = x, y, at_y
            y = low + ratio * (high - low)
            at_y = profile(y)
    product = min((*endpoints, (low + high) / 2), key=lambda value: profile(value)[0])
    depth = profile(product)[1]

    rr = rd = dd = 0.0
    width = (1 - product) ** 2
    for x, _, weight in samples:
        den = width + product * x
        jac_r = -depth * x * (1 - product ** 2) / den ** 2
        jac_d = width / den
        rr += weight * jac_r ** 2
        rd += weight * jac_r * jac_d
        dd += weight * jac_d ** 2
    determinant = rr * dd - rd ** 2
    covariance = (dd / determinant, -rd / determinant, rr / determinant)
    return Fit(product, depth, covariance)


def predict_reading(fit, spec, branch):
    return expected_values(*fit.parameters(branch), spec)


def resolving_distribution(fit, spec, branch):
    """Predict the resolving scalar plus its propagated fit and measurement noise."""
    def response(product, depth):
        mean = expected_values(*branch_coefficients(product, depth, branch), spec)[0]
        return mean[0] if spec["kind"] == "field" else mean

    product, depth = fit.product, fit.depth
    step = 1e-6
    grad_r = (response(product + step, depth) - response(product - step, depth)) / (2 * step)
    lower, upper = max(0.0, depth - step), min(1.0, depth + step)
    grad_d = (response(product, upper) - response(product, lower)) / (upper - lower)
    rr, rd, dd = fit.covariance
    variance = max(0.0, rr * grad_r ** 2 + 2 * rd * grad_r * grad_d + dd * grad_d ** 2)
    sigma = math.sqrt(variance + spec["noise"]["sigma_per_component"] ** 2)
    return response(product, depth), sigma


def log_likelihood(value, distribution):
    mean, sigma = distribution
    return -0.5 * ((value - mean) / sigma) ** 2 - math.log(sigma)


def sigmoid(log_odds):
    if log_odds >= 0:
        return 1 / (1 + math.exp(-log_odds))
    odds = math.exp(log_odds)
    return odds / (1 + odds)


def posterior(fit, observations):
    odds = 0.0
    for obs in observations:
        if obs["source"] in RESOLVING_ACTIONS:
            value = obs["values"][0]
            if obs["kind"] == "field":
                value = value[0]  # The imaginary component has the same mean for both branches.
            under, over = (resolving_distribution(fit, obs, branch) for branch in BRANCHES)
            odds += log_likelihood(value, under) - log_likelihood(value, over)
    return sigmoid(odds)
