from collections.abc import Awaitable, Callable

type ReadinessCheck = Callable[[], Awaitable[None]]


def get_readiness_checks() -> dict[str, ReadinessCheck]:
    raise NotImplementedError


async def check_postgres(url: str) -> None:
    raise NotImplementedError


async def check_redis(url: str) -> None:
    raise NotImplementedError
