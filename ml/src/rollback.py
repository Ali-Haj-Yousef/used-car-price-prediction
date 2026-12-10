"""Point the champion alias back to a previously approved model version.

    python ml/src/rollback.py --version 4 [--allow-unapproved] [--reason "..."]

Only the alias moves; no model is retrained or deleted. Afterwards the
workflow redeploys the app (which resolves the alias at startup) and checks
the live version. The change is logged as an MLflow run.
"""

import argparse
import sys

import mlflow
import registry
from mlflow.exceptions import MlflowException


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True)
    parser.add_argument("--allow-unapproved", action="store_true",
                        help="allow versions registered before continuous training existed")
    parser.add_argument("--reason", default="manual rollback")
    args = parser.parse_args()

    client = registry.configure()
    try:
        target = client.get_model_version(registry.MODEL_NAME, args.version)
    except MlflowException:
        print(f"Version {args.version} of {registry.MODEL_NAME} does not exist.")
        return 1
    if (target.tags or {}).get("approved") != "true" and not args.allow_unapproved:
        print(f"Version {args.version} was never approved by continuous training. "
              "Re-run with --allow-unapproved to use it anyway.")
        return 1

    current = registry.get_champion(client)
    previous = current.version if current else ""
    if previous == str(args.version):
        print(f"Version {args.version} is already the champion.")
    else:
        client.set_registered_model_alias(registry.MODEL_NAME, registry.ALIAS, args.version)
        print(f"Moved '{registry.ALIAS}' from v{previous or 'none'} to v{args.version}.")

    with mlflow.start_run(run_name=f"rollback-to-v{args.version}"):
        mlflow.set_tags({
            "ct_run": "rollback",
            "champion_version_before": previous or "none",
            "champion_version_after": str(args.version),
            "reason": args.reason,
        })

    registry.write_outputs(champion_version=args.version, previous_version=previous)
    registry.write_summary(
        f"### Rollback\n\nChampion moved from **v{previous or 'none'}** to "
        f"**v{args.version}**. Reason: {args.reason}\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
