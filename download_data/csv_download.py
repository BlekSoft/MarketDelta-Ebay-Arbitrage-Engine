from core.interfaces import DownloadData
import pandas as pd
from loguru import logger
from typing import Iterator


class CSVDownload(DownloadData):
    """
    NOTE: This is a reference implementation. When adapting this pipeline, you
    must replace the feed URL with your own supplier's CSV/XML endpoint. The
    `clean_feed` parsing logic below is a demonstration of sanitizing typical
    European/German retail data formats and should be modified to match your
    specific source schema.
    """

    def __init__(self, feed_url):
        self.feed_url = feed_url
        logger.debug(f"CSVDownload initialized: feed_url = {self.feed_url}")

    def __str__(self) -> str:
        return f"CSVDownload(url={self.feed_url})"

    def clean_feed(self, feed: pd.DataFrame) -> pd.DataFrame:
        """
        Demonstration method showing how to sanitize raw string data from localized
        wholesale feeds into clean database-ready numeric formats.
        """
        clean_df = feed.copy()

        # Target columns for price transformation (Example Schema)
        price_columns = ['display_price', 'product_price_old', 'delivery_cost']

        for col in price_columns:
            if col in clean_df.columns:
                # 1. Cast entire series to string to ensure regex stability
                clean_df[col] = clean_df[col].astype(str)

                # 2. Normalize European comma decimals to standard periods
                clean_df[col] = clean_df[col].str.replace(',', '.', regex=False)

                # 3. Strip currency symbols, white spaces, and non-numeric artifacts
                clean_df[col] = clean_df[col].str.replace(r'[^0-9.]', '', regex=True)

                # 4. Cast to float values, forcing operational anomalies to NaN
                clean_df[col] = pd.to_numeric(clean_df[col], errors='coerce')

                # 5. Prevent database integrity constraints by filling empty records with 0.0
                clean_df[col] = clean_df[col].fillna(0.0)

        return clean_df

    def download_from_source(self) -> Iterator[pd.DataFrame]:
        """Streams raw product files in optimized chunks to control runtime memory consumption."""
        logger.info("Feed download initiated in streaming chunks...")

        # Note: Parameters like sep='|' or compression='gzip' are standard
        # defaults and can be tweaked depending on your target data feed.
        chunks = pd.read_csv(
            self.feed_url,
            compression='gzip',
            sep='|',
            chunksize=500,
            low_memory=False,
            lineterminator='\n'
        )

        for chunks_df in chunks:
            clean_chunk = self.clean_feed(chunks_df)
            yield clean_chunk