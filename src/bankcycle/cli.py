import argparse
import logging
import sys

from bankcycle import db
from bankcycle.ingest import eba, ecb
from bankcycle.logging_conf import log_step, setup_logging
from bankcycle.settings import REPO_ROOT, get_settings

log = logging.getLogger("bankcycle")

DBT_DIR = REPO_ROOT / "dbt"


def cmd_ingest(args: argparse.Namespace) -> None:
    with db.connect() as conn:
        db.init(conn)
        conn.commit()
        eba.run(conn)
        ecb.run(conn)


def cmd_dbt(args: argparse.Namespace) -> None:
    from dbt.cli.main import dbtRunner  # slow import, only needed here

    get_settings()  # loads .env into the environment, where the dbt profile reads PG* from
    dbt_args = [*args.dbt_args, "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    with log_step(log, "dbt", file=" ".join(args.dbt_args)):
        result = dbtRunner().invoke(dbt_args)
        if not result.success:
            raise RuntimeError(f"dbt {' '.join(args.dbt_args)} failed")


def cmd_analyze(args: argparse.Namespace) -> None:
    from bankcycle.analysis import sensitivity  # pandas and statsmodels are slow to import

    with db.connect() as conn:
        sensitivity.run(conn)


def cmd_run(args: argparse.Namespace) -> None:
    cmd_ingest(args)
    cmd_dbt(argparse.Namespace(dbt_args=["build"]))
    cmd_analyze(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bankcycle")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ingest", help="load the EBA files and the ECB rates into the raw schema")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("dbt", help="run dbt with the settings from .env, e.g. `bankcycle dbt build`")
    p.add_argument("dbt_args", nargs=argparse.REMAINDER, help="passed to dbt unchanged")
    p.set_defaults(func=cmd_dbt)

    p = sub.add_parser("analyze", help="estimate rate sensitivities and write them to reports/")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("run", help="the whole pipeline: ingest, dbt build, analyze")
    p.set_defaults(func=cmd_run)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging()
    try:
        args.func(args)
    except Exception as exc:
        log.error("%s: %s", args.command, exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
