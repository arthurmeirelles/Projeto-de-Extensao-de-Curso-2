import logging


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger once. Safe to call multiple times."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )