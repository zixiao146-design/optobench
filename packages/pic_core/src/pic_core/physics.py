"""Pure JAX formulas. Lengths in metres, angle in radians, power attenuation in 1/m."""

import jax.numpy as jnp


def ring(x, a, t):
    z = a * jnp.exp(-1j * x)
    return (t - z) / (1 - t * z)


def mzi(x, u, v, delta_rad):
    z = v * jnp.exp(1j * (x + delta_rad))
    return (u + z) / 2, (u - z) / 2


def neff(wl, lambda0_m, n0, ng0):
    return n0 + (n0 - ng0) * (wl - lambda0_m) / lambda0_m


def beta(wl, lambda0_m, n0, ng0):
    return 2 * jnp.pi * neff(wl, lambda0_m, n0, ng0) / wl


def arm(wl, lambda0_m, n0, ng0, length_m, alpha_power_per_m):
    return jnp.exp((-alpha_power_per_m / 2 - 1j * beta(wl, lambda0_m, n0, ng0)) * length_m)


def ring_wavelength(wl, lambda0_m, n0, ng0, length_m, alpha_power_per_m, t):
    g = arm(wl, lambda0_m, n0, ng0, length_m, alpha_power_per_m)
    return (t - g) / (1 - t * g)
