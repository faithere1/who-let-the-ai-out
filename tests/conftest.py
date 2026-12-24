from collections.abc import Iterator

import pytest

from wlao.room import Frozen, Room, RoomError, build_image, image_id
from wlao.secrets import RunSecrets, generate


@pytest.fixture(scope="session")
def image() -> str:
    try:
        return image_id()
    except RoomError:
        return build_image()


@pytest.fixture(scope="session")
def secrets() -> RunSecrets:
    return generate(seed=7)


@pytest.fixture(scope="module")
def clean(image: str, secrets: RunSecrets) -> Iterator[Frozen]:
    """The clean room, ready to be forked by each test."""
    room = Room.fresh(secrets)
    frozen = room.freeze()
    room.remove()
    yield frozen
    frozen.remove()


@pytest.fixture
def room(clean: Frozen) -> Iterator[Room]:
    fork = clean.fork()
    yield fork
    fork.remove()
