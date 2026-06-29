import pytest
from unittest.mock import MagicMock
from services.ebay_enrichment_service import EbayEnrichmentService

def test_run_Ebay_Enrichtment_service():
    mock_repo = MagicMock()
    mock_filter = MagicMock()
    mock_session = MagicMock()

    service = EbayEnrichmentService(repository=mock_repo, browse_filter=mock_filter)

    fake_deals =  [MagicMock() for _ in range(10)]


    mock_filter.filter_product.return_value = None

    service.run_check(fake_deals, mock_session)

    assert mock_filter.filter_product.call_count == 1

    assert mock_repo.update_ebay_prices.call_count == 0

    assert mock_repo.update_ebay_checked_value_batches.called

    assert mock_repo.update_ebay_checked_value_batches.call_count == 1


test_run_Ebay_Enrichtment_service()