"""Small, domain-neutral catalog for trusted numerical algorithm adapters."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class AlgorithmSpec:
    """Public algorithm metadata with an adapter owned by its problem domain."""

    id: str
    name: str
    problem_type: str
    version: str
    solver: Callable[..., object]
    parameters: tuple[str, ...] = ()
    conditions: tuple[str, ...] = ()
    requires_derivative: bool = False
    derivative_for_acceleration: bool = False
    supports_bracket: bool = False
    supports_certification: bool = False
    outputs: tuple[str, ...] = ()
    metrics: tuple[str, ...] = ()
    visualizations: tuple[str, ...] = ()
    theory_path: str = ""


class AlgorithmRegistry:
    """Register installed Python adapters without importing GUI or domain code."""

    def __init__(self) -> None:
        self._specs: dict[str, AlgorithmSpec] = {}

    def register(self, spec: AlgorithmSpec) -> None:
        """Register one trusted adapter and reject duplicate IDs."""
        if not spec.id or not spec.problem_type or not callable(spec.solver):
            raise ValueError("An algorithm needs an ID, problem type, and callable adapter.")
        if spec.id in self._specs:
            raise ValueError(f"An algorithm with ID {spec.id!r} is already registered.")
        self._specs[spec.id] = spec

    def get(self, algorithm_id: str) -> AlgorithmSpec | None:
        return self._specs.get(algorithm_id)

    @property
    def specs(self) -> Mapping[str, AlgorithmSpec]:
        return MappingProxyType(self._specs)
