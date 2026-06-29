from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, func, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .db_setup import Base

class Product(Base):
    __tablename__ = 'monitor_products'
    id = Column(Integer, primary_key=True)
    ean = Column(String(20), index=True)  # Index für schnelle Suche
    brand = Column(String(50))
    title = Column(String(255))
    url = Column(Text)
    merchant = Column(String(50), nullable=True)
    product_index = Column(Integer)

    price = Column(Float)
    total_price = Column(Float)
    delivery_cost = Column(Float, nullable=True)
    old_price = Column(Float, nullable=True)

    amazon_avg_price = Column(Float, nullable=True)
    last_keepa_check = Column(DateTime, nullable=True)

    is_interesting = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships (Fully synchronized with the unified supplier naming convention)
    history = relationship('PriceHistory', back_populates='product_supplier')
    detected_deals = relationship('DetectedDeal', back_populates='product_supplier')
    sold_items_api_history = relationship('SoldItemsApiHistory', back_populates='product_supplier')


class ProductEbay(Base):
    __tablename__ = 'monitor_products_ebay'
    id = Column(Integer, primary_key=True)
    epid = Column(String(20), index=True)  # Index für schnelle Suche
    ean = Column(String(20), index=True)  # Index für schnelle Suche
    item_id = Column(String)
    title = Column(String(255))
    url = Column(Text)

    price = Column(Float)
    total_price = Column(Float)
    delivery_cost = Column(Float, nullable=True)

    condition = Column(Text)
    category_id = Column(Text)
    category_name = Column(Text)

    is_interesting = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    history = relationship('PriceHistoryEbay', back_populates='product_ebay')
    detected_deals = relationship('DetectedDeal', back_populates='product_ebay')
    sold_items_api_history = relationship('SoldItemsApiHistory', back_populates='product_ebay')


class ProductEbayBWare(Base):
    __tablename__ = 'monitor_products_ebay_bware'
    id = Column(Integer, primary_key=True)
    epid = Column(String(20), index=True)  # Index für schnelle
    ean = Column(String(20), index=True)  # Index für schnelle Suche
    item_id = Column(String)
    title = Column(String(255))
    url = Column(Text)

    price = Column(Float)
    total_price = Column(Float)
    delivery_cost = Column(Float, nullable=True)

    condition = Column(Text)
    category_id = Column(Text)
    category_name = Column(Text)

    is_interesting = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    # Relationships
    history = relationship('PriceHistoryEbayBWare', back_populates='product_ebay_bware')
    detected_deals = relationship('DetectedDeal', back_populates='product_ebay_bware')
    sold_items_api_history = relationship('SoldItemsApiHistory', back_populates='product_ebay_bware')


class PriceHistory(Base):
    __tablename__ = 'price_history'
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('monitor_products.id'), index=True)
    price = Column(Float, index=True)
    timestamp = Column(DateTime, default=func.now(), onupdate=func.now(), index=True)

    product_supplier = relationship('Product', back_populates='history')


class PriceHistoryEbay(Base):
    __tablename__ = 'price_history_ebay'
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('monitor_products_ebay.id'), index=True)
    price = Column(Float, index=True)
    timestamp = Column(DateTime, default=func.now(), onupdate=func.now(), index=True)

    product_ebay = relationship('ProductEbay', back_populates='history')


class PriceHistoryEbayBWare(Base):
    __tablename__ = 'price_history_ebay_bware'
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('monitor_products_ebay_bware.id'), index=True)
    price = Column(Float, index=True)
    timestamp = Column(DateTime, default=func.now(), onupdate=func.now(), index=True)

    product_ebay_bware = relationship('ProductEbayBWare', back_populates='history')


class DetectedDeal(Base):
    __tablename__ = 'detected_deal'
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('monitor_products.id'), index=True)
    product_ebay_id = Column(Integer, ForeignKey('monitor_products_ebay.id'), nullable=True, index=True)
    product_ebay_bware_id = Column(Integer, ForeignKey('monitor_products_ebay_bware.id'), nullable=True, index=True)
    detected_price = Column(Integer)
    avg_price = Column(Integer)
    ebay_median_price = Column(Integer)
    detected_price_last_ebay_check = Column(Integer)
    ebay_category_id = Column(String)
    ebay_category_name = Column(String)
    active_ebay_listings = Column(Integer)
    ebay_checked = Column(Integer, default=0)
    last_ebay_check = Column(DateTime)
    last_sold_item_check = Column(DateTime)
    last_price_change = Column(DateTime)
    ebay_search_title = Column(String)

    sold_items_checked = Column(Integer, default=0)
    sell_through_rate = Column(Float)  # Erfolgswahrscheinlichkeit
    market_stability = Column(Float)  # Preis-Schwankung
    sales_velocity = Column(Integer)  # Verkäufe letzte 30 Tage
    competition_count = Column(Integer)  # Anzahl der Mitbewerber
    analysis_sample_size = Column(Integer) # Wie viele Items wurden gefunden
    median_sale_price = Column(Float)
    days_to_sell = Column(Integer)
    potential_profit = Column(Integer)

    score_profit = Column(Float, default=0.0)
    score_str = Column(Float, default=0.0)
    score_confidence = Column(Float, default=0.0)
    score_stability = Column(Float, default=0.0)
    score_velocity = Column(Float, default=0.0)
    score_competition = Column(Float, default=0.0)
    score_overall = Column(Float, default=0.0, index=True)

    scored_checked = Column(Integer, default=0)

    good_deal = Column(Integer, default=0)
    deal_sent = Column(Integer, default=0)

    deal_hash = Column(String)  # Besteht aus EAN und Price

    # Symmetrical relationship mapping
    product_supplier = relationship('Product', back_populates='detected_deals')
    product_ebay = relationship('ProductEbay', back_populates='detected_deals')
    product_ebay_bware = relationship('ProductEbayBWare', back_populates='detected_deals')

    timestamp = Column(DateTime, default=func.now(), index=True)

    @property
    def product(self):
        """Resolves and returns the underlying polymorphic product model linked to this detected deal entry."""
        if self.product_id is not None:
            return self.product_supplier

        if self.product_ebay_id is not None:
            return self.product_ebay

        if self.product_ebay_bware_id is not None:
            return self.product_ebay_bware

        return None


class User(Base):
    __tablename__ = 'user'
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=func.now())


class UserDeals(Base):
    __tablename__ = 'user_deals'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('user.id'), index=True)
    deal_id = Column(Integer, ForeignKey('detected_deal.id'), index=True)

    __table_args__ = (UniqueConstraint('user_id', 'deal_id', name='_user_deal_uc'),)


class SoldItemsApiHistory(Base):
    __tablename__ = 'sold_items_api_history'
    id = Column(Integer, primary_key=True)
    ean = Column(String(20), index=True)
    epid = Column(String(20))
    title = Column(String(255))
    search_keyword = Column(String(255))
    results = Column(Integer)
    product_id = Column(Integer, ForeignKey('monitor_products.id'), index=True)
    product_ebay_id = Column(Integer, ForeignKey('monitor_products_ebay.id'), nullable=True, index=True)
    product_ebay_bware_id = Column(Integer, ForeignKey('monitor_products_ebay_bware.id'), nullable=True, index=True)

    product_supplier = relationship('Product', back_populates='sold_items_api_history')
    product_ebay = relationship('ProductEbay', back_populates='sold_items_api_history')
    product_ebay_bware = relationship('ProductEbayBWare', back_populates='sold_items_api_history')

    timestamp = Column(DateTime, index=True)