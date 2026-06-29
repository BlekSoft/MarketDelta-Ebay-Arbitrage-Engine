from loguru import logger
from textwrap import dedent
from database.db_models import DetectedDeal

class MessageBuilder:
    def __init__(self) -> None:
        pass

    def build_message_telegram(self, deals: list[DetectedDeal]) -> list[str]:
        """Orchestrates the dispatch pipeline by converting verified deals into a collection of formatted Telegram message strings."""
        logger.info(f"Build Telegram Messages gestartet. {len(deals)} Deals werden verarbeitet...")
        messages = [self.get_message_telegram(self.get_deal_values(d)) for d in deals]
        logger.success(f"Build Telegram Messages beendet. {len(messages)} Messages wurden erzeugt.")
        return messages

    @staticmethod
    def get_deal_values(deal: DetectedDeal) -> dict:
        """Extracts raw database object fields and flattens them into a unified dictionary for template rendering."""
        result = {}

        result['title'] = deal.product.title
        result['shop_price'] = deal.product.price
        result['delivery_cost'] = deal.product.delivery_cost
        result['shop_price_total'] = deal.detected_price
        result['shop_url'] = deal.product.url

        result['listed_ebay_min_price'] = deal.ebay_median_price
        result['active_ebay_listings'] = deal.active_ebay_listings

        result['median_sale_price'] = deal.median_sale_price
        result['days_to_sell'] = deal.days_to_sell
        result['sale_through_rate'] = deal.sell_through_rate
        result['market_stability'] = deal.market_stability
        result['sales_velocity'] = deal.sales_velocity
        result['competition_count'] = deal.competition_count

        result['score_profit'] = deal.score_profit
        result['score_str'] = deal.score_str
        result['score_confidence'] = deal.score_confidence
        result['score_stability'] = deal.score_stability
        result['score_velocity'] = deal.score_velocity
        result['score_competition'] = deal.score_competition
        result['score_overall'] = deal.score_overall

        return result

    @staticmethod
    def get_message_telegram(deal_values: dict) -> str:
        """Compiles extracted marketplace metrics into a highly human-readable, HTML-formatted Telegram notification string."""
        return dedent(f"""
        🛒 <b>{deal_values['title']}</b>

        💰 <b>Einkaufs Preis:</b> {deal_values['shop_price']}€
        🚚 <b>Versand Preis:</b> {deal_values['delivery_cost']}€
        💸 <b>Total Preis:</b> {deal_values['shop_price_total']}€
        💎 <b>möglicher Profit:</b> {round(deal_values['median_sale_price'] - deal_values['shop_price_total'], 2)}€

        📉 <b>Gelisteter eBay min Preis:</b> {round(deal_values['listed_ebay_min_price'], 2)}€
        📦 <b>Aktive ebay Listings:</b> {deal_values['active_ebay_listings']}

        📊 <b>Median Verkaufspreis eBay:</b> {deal_values['median_sale_price']}€
        ⏱ <b>Days to Sell:</b> {deal_values['days_to_sell']}
        🔁 <b>Abverkaufsquote:</b> {round(deal_values['sale_through_rate'], 2)}%
        📉 <b>Preis Stabilität:</b> {round(deal_values['market_stability'], 2)}%
        🚀 <b>Verkäufe in 30 Tagen:</b> {deal_values['sales_velocity']}
        ⚔️ <b>Konkurenten am Markt:</b> {deal_values['competition_count']}

        🧠 <b>Scores</b>
        💵 Profit: {round(deal_values['score_profit'])} / 100
        📈 Abverkaufsquote: {round(deal_values['score_str'])} / 100
        🎯 Confidence: {round(deal_values['score_confidence'])} / 100
        🧊 Preis Stabilität: {round(deal_values['score_stability'])} / 100
        ⚡ Verkäufe in 30 Tagen: {round(deal_values['score_velocity'])} / 100
        ⚔️ Konkurenz: {round(deal_values['score_competition'])} / 100
        🏁 <b>Overall:</b> {round(deal_values['score_overall'])} / 100

        🔗 <a href="{deal_values['shop_url']}">Zum Deal</a>
        """).strip()