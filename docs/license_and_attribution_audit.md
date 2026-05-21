# License and Attribution Audit

## Project license status

The project records MIT license metadata in `pyproject.toml` and includes a
repository `LICENSE` file. This audit is local-only and does not query external
license databases.

## Third-party dependency boundary

Runtime dependencies are Python package dependencies declared in
`pyproject.toml`. Frontend dependencies are separate under `frontend/` and are
not Python package dependencies.

Open-source solver names such as Gmsh, Meep, MPB, Optiland, and Elmer are
referenced for optional/manual validation workflows. They are not bundled in the
Python package and are not required by default. COMSOL, Zemax, Lumerical, and
other proprietary solver workflows are not default dependencies.

## Materials and assets

Material data is preview/design-assist information and must be user-verified.
It is not a production material database and does not establish optical
correctness. No bundled font or third-party asset claim is made here unless an
asset is already present in the repository and covered by the normal repository
license/attribution review.

## Publication boundary

PyPI remains unpublished and PyPI publication approval is not granted. This
license and attribution audit does not authorize PyPI upload, TestPyPI upload,
tag creation, GitHub release creation, production-grade validation claims,
formal convergence proof claims, or optical correctness claims.

