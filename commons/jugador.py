from dataclasses import dataclass, field


@dataclass(frozen=True)
class jugador:
    """Jugador identificado por su nick."""

    nick: str
    main: str
