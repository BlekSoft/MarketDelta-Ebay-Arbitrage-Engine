from loguru import logger
import sys
from utils.project_root import PROJECT_ROOT

def start_logger() -> None:
    logger.remove()

    pipeline_log_path = PROJECT_ROOT / "log" / "pipeline.log"
    ebay_log_path = PROJECT_ROOT / "log" / "ebay_scanner_utils.log"

    logger.add(
        sys.stderr,
        level='INFO',
    )

    logger.add(
        pipeline_log_path,
        rotation='50 MB',
        level='DEBUG',
        filter=lambda record: not record["extra"].get("is_scanner")
    )

    logger.add(
        ebay_log_path,
        rotation='50 MB',
        level='DEBUG',
        filter=lambda record: record["extra"].get("is_scanner")
    )

#TODO Logs löschen vor upload