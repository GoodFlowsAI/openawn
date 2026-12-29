"""docker-compose.yml: nothing we start may be reachable from another machine."""

from pathlib import Path

import yaml

COMPOSE_FILE = Path(__file__).parents[3] / "docker-compose.yml"


def test_every_port_answers_only_on_this_machine() -> None:
    services = yaml.safe_load(COMPOSE_FILE.read_text())["services"]
    ports = [port for service in services.values() for port in service.get("ports", [])]
    assert len(ports) == 2  # the database and the API
    assert all(str(port).startswith("127.0.0.1:") for port in ports)
