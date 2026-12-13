"""Run the full pipeline: extract -> quality -> transform -> load."""
import logging
import time

from extract import extract
from load import load
from quality import run_quality_checks
from transform import transform

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
)
log = logging.getLogger("pipeline")


def run() -> None:
    start = time.perf_counter()

    data = extract()
    log.info("Extracted %d units x %d columns", *data.shape)

    profile, summary = run_quality_checks(data)
    log.info("Quality: kept %d of %d sensors", summary["sensors_kept"], summary["sensors"])

    tables = transform(data, profile)
    log.info("Transformed: %s", {name: len(t) for name, t in tables.items()})

    counts = load()
    for name, table in tables.items():
        if counts[name] != len(table):
            raise RuntimeError(
                f"Row count mismatch in {name}: expected {len(table)}, loaded {counts[name]}"
            )
    log.info("Loaded and reconciled: %s", counts)
    log.info("Pipeline finished in %.1f s", time.perf_counter() - start)


if __name__ == "__main__":
    run()