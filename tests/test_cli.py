from types import SimpleNamespace

import pytest
from dbt.cli import main as dbt_main

from bankcycle import cli


@pytest.fixture
def fake_dbt(monkeypatch):
    calls: list[list[str]] = []
    outcome = {"success": True}

    class FakeRunner:
        def invoke(self, args):
            calls.append(args)
            return SimpleNamespace(success=outcome["success"])

    monkeypatch.setattr(dbt_main, "dbtRunner", FakeRunner)
    return calls, outcome


def test_dbt_passes_args_and_project_dir(fake_dbt):
    calls, _ = fake_dbt

    assert cli.main(["dbt", "build", "--select", "staging"]) == 0

    (args,) = calls
    assert args[:3] == ["build", "--select", "staging"]
    assert args[args.index("--project-dir") + 1] == str(cli.DBT_DIR)
    assert args[args.index("--profiles-dir") + 1] == str(cli.DBT_DIR)


def test_dbt_failure_returns_1(fake_dbt):
    _, outcome = fake_dbt
    outcome["success"] = False

    assert cli.main(["dbt", "test"]) == 1
