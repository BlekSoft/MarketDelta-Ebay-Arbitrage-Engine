import base64
import httpx
from loguru import logger
from dotenv import load_dotenv, find_dotenv
import os
import time
from core.interfaces import API
import urllib.parse
from utils.api_limiter import ApiLimiter

load_dotenv(find_dotenv())

class OfficialEbayAPI(API):
    def __init__(self, api_limiter: ApiLimiter) -> None:
        self.ebay_client_secret = os.getenv("EBAY_CLIENT_SECRET")
        self.ebay_client_id = os.getenv("EBAY_CLIENT_ID")
        self.ebay_token_url = "https://api.ebay.com/identity/v1/oauth2/token"
        self.ebay_api_browse_url = "https://api.ebay.com/buy/browse/v1/item_summary/search"
        self.ebay_api_item_url = "https://api.ebay.com/buy/browse/v1/item/"
        self.timeout_config = httpx.Timeout(10.0, connect=5.0)
        self.http_transport = httpx.HTTPTransport(retries=5)
        self.client = httpx.Client(transport=self.http_transport, timeout=self.timeout_config)
        self.api_limiter = api_limiter
        self.api_counter_json_name = "official_ebay_api_counter"
        self._ebay_token = None
        self.token_expires = 0

    def __del__(self) -> None:
        try:
            if hasattr(self, 'client') and self.client:
                self.client.close()
        except Exception:
            pass

    def _get_fresh_ebay_token(self, client: httpx.Client) -> tuple[str, int] | tuple[None, int]:
        """Requests a new OAuth 2.0 access token from the eBay API using client credentials authorization."""
        auth_str = f"{self.ebay_client_id}:{self.ebay_client_secret}"
        auth_b64 = base64.b64encode(auth_str.encode()).decode()
        lifetime = 2700

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth_b64}"
        }

        data = {
            "grant_type": "client_credentials",
            "scope": "https://api.ebay.com/oauth/api_scope"
        }

        try:
            response = client.post(self.ebay_token_url, headers=headers, data=data)
            response.raise_for_status()
            token_data = response.json()
            return token_data.get("access_token"), lifetime

        except httpx.TimeoutException:
            logger.warning("eBay Token API Timeout")
            return None, lifetime
        except httpx.HTTPStatusError as e:
            logger.warning(f"eBay Token API Status Error: {e}")
            return None, lifetime
        except httpx.RequestError as e:
            logger.warning(f"eBay Token API Fehler: {e}")
            return None, lifetime

    @property
    def ebay_token(self) -> str:
        """Provides the active eBay access token, automatically refreshing it if it is missing or near expiration."""
        actual_time = time.time()

        if self._ebay_token is None or actual_time >= (self.token_expires - 290):
            new_token, lifetime = self._get_fresh_ebay_token(self.client)

            self._ebay_token = new_token
            self.token_expires = actual_time + lifetime

        return self._ebay_token

    def fetch_products(self, keyword: str, account_type: str = "BUSINESS", api_limit=float("inf"), sort: str = None) -> \
    list[dict] | None:
        """Queries the official eBay Browse API to retrieve paginated new fixed-price listings for the German marketplace."""
        headers = {
            "Authorization": f"Bearer {self.ebay_token}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_DE"
        }

        raw_filter = f"conditions:{{NEW}},buyingOptions:{{FIXED_PRICE}},itemLocationCountry:DE,sellerAccountTypes:{{{account_type}}}"

        offset = 0
        limit = 200
        max_requests = 5
        total_items = float('inf')
        all_results = []

        while offset < total_items:
            params = {
                "q": keyword,
                "limit": limit,
                "offset": offset,
                "filter": raw_filter,
            }
            if sort is not None:
                params["sort"] = sort

            try:
                if self.api_limiter.get_api_counter(self.api_counter_json_name) >= api_limit:
                    logger.warning("Official Ebay API Limit erreicht.")
                    return all_results
                response = self.client.get(url=self.ebay_api_browse_url, headers=headers, params=params)
                self.api_limiter.set_api_counter(self.api_counter_json_name)

                response.raise_for_status()  # raised bei status_code != 200
                response_json = response.json()
                if not response_json.get('itemSummaries'):
                    logger.debug("Keine weiteren Artikel gefunden")
                    break

                total_items = response_json.get('total', 0)
                all_results.append(response_json)


            except httpx.TimeoutException:
                logger.warning("eBay API Timeout")
                break

            except httpx.HTTPStatusError as e:
                logger.warning(f"eBay API Status Error: {e}")
                break

            except httpx.RequestError as e:
                logger.warning(f"eBay API Fehler: {e}")
                break

            if len(all_results) >= max_requests:
                break
            offset += limit

        return all_results

    def fetch_item(self, item_id: str) -> dict | None:
        """Retrieves single ebay item details."""
        headers = {
            "Authorization": f"Bearer {self.ebay_token}",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_DE"
        }

        item_id_encoded = urllib.parse.quote(item_id, safe="")
        url = f"{self.ebay_api_item_url}/{item_id_encoded}"

        try:
            response = self.client.get(url=url, headers=headers)
            response.raise_for_status()
            return response.json()

        except httpx.TimeoutException:
            logger.warning("eBay API Timeout")
            return None

        except httpx.HTTPStatusError as e:
            logger.warning(f"eBay API Status Error: {e}")
            return None

        except httpx.RequestError as e:
            logger.warning(f"eBay API Fehler: {e}")
            return None

