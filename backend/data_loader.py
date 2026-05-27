from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Iterable, Literal

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
DEMO_DATA_DIR = BASE_DIR / "data" / "demo"
OLIST_DATA_DIR = BASE_DIR / "data" / "olist"

DatasetSource = Literal["auto", "olist", "demo"]

DEMO_REQUIRED_TABLES = (
    "orders",
    "order_items",
    "products",
    "customers",
    "reviews",
    "payments",
    "inventory",
    "ads",
)

INTERNAL_TABLES = (
    "orders",
    "order_items",
    "products",
    "customers",
    "reviews",
    "payments",
    "inventory",
    "ads",
    "sellers",
)

OLIST_FILES: dict[str, str] = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "payments": "olist_order_payments_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}

DATE_COLUMNS: dict[str, list[str]] = {
    "orders": ["order_date", "promised_delivery_date", "delivered_date"],
    "customers": ["signup_date"],
    "reviews": ["review_date"],
    "inventory": ["last_restock_date"],
    "ads": ["date"],
}

CATEGORY_ZH: dict[str, str] = {
    "agro_industry_and_commerce": "农牧工业",
    "air_conditioning": "家用电器",
    "art": "艺术收藏",
    "arts_and_craftmanship": "手工艺品",
    "audio": "影音设备",
    "auto": "汽车用品",
    "baby": "母婴用品",
    "bed_bath_table": "家居家纺",
    "books_general_interest": "图书文具",
    "books_imported": "进口图书",
    "books_technical": "技术图书",
    "cds_dvds_musicals": "音乐影像",
    "christmas_supplies": "节庆用品",
    "cine_photo": "摄影摄像",
    "computers": "电脑整机",
    "computers_accessories": "电脑配件",
    "consoles_games": "游戏娱乐",
    "construction_tools_construction": "装修工具",
    "construction_tools_lights": "灯具照明",
    "construction_tools_safety": "安防工具",
    "cool_stuff": "创意好物",
    "costruction_tools_garden": "园艺工具",
    "costruction_tools_tools": "五金工具",
    "diapers_and_hygiene": "个护清洁",
    "drinks": "饮品冲调",
    "dvds_blu_ray": "影视光盘",
    "electronics": "数码电子",
    "fashion_bags_accessories": "箱包配饰",
    "fashion_childrens_clothes": "童装童鞋",
    "fashion_male_clothing": "男装服饰",
    "fashion_shoes": "鞋靴服饰",
    "fashion_sport": "运动服饰",
    "fashion_underwear_beach": "内衣泳装",
    "fixed_telephony": "通讯设备",
    "flowers": "鲜花绿植",
    "food": "食品生鲜",
    "food_drink": "食品饮料",
    "furniture_bedroom": "卧室家具",
    "furniture_decor": "家具装饰",
    "furniture_living_room": "客厅家具",
    "furniture_mattress_and_upholstery": "床垫软装",
    "garden_tools": "园艺工具",
    "health_beauty": "健康美妆",
    "home_appliances": "生活电器",
    "home_appliances_2": "厨房电器",
    "home_comfort_2": "家居舒适",
    "home_confort": "家居舒适",
    "home_construction": "家装建材",
    "housewares": "厨具餐具",
    "industry_commerce_and_business": "商业用品",
    "kitchen_dining_laundry_garden_furniture": "厨房餐厨",
    "la_cuisine": "厨房用品",
    "luggage_accessories": "旅行箱包",
    "market_place": "市场商品",
    "music": "音乐乐器",
    "musical_instruments": "乐器配件",
    "office_furniture": "办公家具",
    "party_supplies": "派对用品",
    "perfumery": "香水香氛",
    "pet_shop": "宠物用品",
    "security_and_services": "安防服务",
    "signaling_and_security": "标识安防",
    "small_appliances": "小家电",
    "small_appliances_home_oven_and_coffee": "厨房小电",
    "sports_leisure": "运动户外",
    "stationery": "办公文具",
    "tablets_printing_image": "平板打印",
    "telephony": "手机通讯",
    "toys": "玩具模型",
    "watches_gifts": "腕表礼品",
}

DEFAULT_PRODUCT_TEMPLATES = ["精选好物", "热销单品", "家庭实用套装", "高性价比商品", "品质生活单品"]

PRODUCT_TEMPLATES_ZH: dict[str, list[str]] = {
    "health_beauty": ["胶原蛋白护理套装", "家用美容仪", "维生素营养组合", "保湿护肤礼盒", "健康护理套装"],
    "computers_accessories": ["无线键鼠套装", "高速路由器", "笔记本扩展坞", "游戏耳机", "移动存储套装"],
    "bed_bath_table": ["纯棉四件套", "浴室收纳套装", "轻奢床品组合", "吸水毛巾礼盒", "卧室整理套装"],
    "furniture_decor": ["北欧装饰柜", "客厅边几", "墙面装饰套装", "家用收纳架", "简约置物柜"],
    "sports_leisure": ["居家健身套装", "户外运动背包", "瑜伽训练垫", "骑行配件套装", "运动恢复用品"],
    "housewares": ["厨房收纳套装", "不锈钢锅具", "餐具组合", "保温水壶", "家用清洁工具"],
    "watches_gifts": ["商务腕表礼盒", "情侣腕表套装", "节日礼品套装", "轻奢手表", "创意礼品盒"],
    "telephony": ["智能手机配件", "快充数据线", "蓝牙耳机", "手机保护套", "车载手机支架"],
    "electronics": ["智能音箱", "高清投影配件", "无线音频设备", "数码充电套装", "家用电子配件"],
    "toys": ["益智积木套装", "儿童遥控玩具", "亲子桌游", "模型玩具套装", "早教玩具"],
    "baby": ["婴儿护理套装", "宝宝安抚玩具", "母婴出行用品", "儿童餐具组合", "婴儿床品"],
    "pet_shop": ["宠物清洁套装", "猫狗玩具组合", "宠物出行包", "宠物喂食器", "宠物护理用品"],
    "auto": ["车载收纳套装", "汽车清洁用品", "行车配件组合", "车载充电器", "汽车装饰套件"],
    "perfumery": ["香氛护理套装", "淡香水礼盒", "身体护理组合", "家居香薰", "精致香氛单品"],
    "office_furniture": ["人体工学办公椅", "办公收纳柜", "电脑桌", "文件整理架", "会议室配件"],
    "stationery": ["办公文具套装", "学习笔记本", "桌面整理组合", "绘图文具", "文件收纳夹"],
    "garden_tools": ["园艺修剪套装", "阳台种植工具", "庭院清洁用品", "花园收纳架", "浇灌工具"],
}


@dataclass(frozen=True)
class DataStore:
    orders: pd.DataFrame
    order_items: pd.DataFrame
    products: pd.DataFrame
    customers: pd.DataFrame
    reviews: pd.DataFrame
    payments: pd.DataFrame
    inventory: pd.DataFrame
    ads: pd.DataFrame
    sellers: pd.DataFrame
    source: Literal["olist", "demo"] = "demo"
    requested_source: str = "auto"
    source_dir: Path = DEMO_DATA_DIR
    missing_olist_files: tuple[str, ...] = ()
    loaded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def row_counts(self) -> dict[str, int]:
        return {table: len(getattr(self, table)) for table in INTERNAL_TABLES}

    def status(self) -> dict[str, object]:
        return {
            "source": self.source,
            "requested_source": self.requested_source,
            "source_dir": str(self.source_dir),
            "loaded_at": self.loaded_at,
            "tables": self.row_counts(),
            "olist_available": not list_missing_olist_files(),
            "missing_olist_files": list(list_missing_olist_files()),
            "fallback_used": (
                self.source == "demo"
                and self.requested_source in {"auto", "olist"}
                and bool(self.missing_olist_files)
            ),
        }


def _empty_sellers() -> pd.DataFrame:
    return pd.DataFrame(columns=["seller_id", "seller_city", "seller_state"])


def _empty_ads() -> pd.DataFrame:
    return pd.DataFrame(columns=["date", "product_id", "impressions", "clicks", "spend"])


def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, low_memory=False)


def _read_demo_csv(data_dir: Path, table: str) -> pd.DataFrame:
    path = data_dir / f"{table}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing demo table: {path}")

    df = _read_csv(path)
    for column in DATE_COLUMNS.get(table, []):
        if column in df.columns:
            df[column] = pd.to_datetime(df[column], errors="coerce")
    return df


def _validate_tables(data_dir: Path, tables: Iterable[str]) -> None:
    missing = [table for table in tables if not (data_dir / f"{table}.csv").exists()]
    if missing:
        raise FileNotFoundError(f"Missing demo CSV files: {', '.join(missing)}")


def list_missing_olist_files(data_dir: Path = OLIST_DATA_DIR) -> tuple[str, ...]:
    return tuple(filename for filename in OLIST_FILES.values() if not (data_dir / filename).exists())


def olist_available(data_dir: Path = OLIST_DATA_DIR) -> bool:
    return not list_missing_olist_files(data_dir)


def _ensure_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for column in columns:
        if column not in df.columns:
            df[column] = pd.NA
    return df[columns]


def _load_category_translation(data_dir: Path) -> pd.DataFrame:
    translation = _read_csv(data_dir / OLIST_FILES["category_translation"])
    return _ensure_columns(
        translation,
        ["product_category_name", "product_category_name_english"],
    )


def _stable_index(value: str, modulo: int) -> int:
    if modulo <= 0:
        return 0
    digest = hashlib.md5(value.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % modulo


def _category_zh(category_en: str) -> str:
    normalized = str(category_en or "unknown").strip()
    return CATEGORY_ZH.get(normalized, "其他商品")


def _generated_product_alias(product_id: str, category_en: str) -> tuple[str, str]:
    normalized_category = str(category_en or "unknown").strip()
    category_zh = _category_zh(normalized_category)
    templates = PRODUCT_TEMPLATES_ZH.get(normalized_category, DEFAULT_PRODUCT_TEMPLATES)
    template = templates[_stable_index(str(product_id), len(templates))]
    short_id = str(product_id)[:6].upper()
    return f"{template} {short_id}", category_zh


def _load_product_aliases(data_dir: Path) -> pd.DataFrame:
    path = data_dir / "product_alias.csv"
    if not path.exists():
        return pd.DataFrame(columns=["product_id", "product_name_alias", "category_alias"])

    aliases = _read_csv(path)
    if "product_id" not in aliases.columns:
        return pd.DataFrame(columns=["product_id", "product_name_alias", "category_alias"])

    if "product_name_zh" in aliases.columns:
        aliases["product_name_alias"] = aliases["product_name_zh"]
    elif "alias_zh" in aliases.columns:
        aliases["product_name_alias"] = aliases["alias_zh"]
    elif "product_name" in aliases.columns:
        aliases["product_name_alias"] = aliases["product_name"]
    else:
        aliases["product_name_alias"] = pd.NA

    if "category_zh" in aliases.columns:
        aliases["category_alias"] = aliases["category_zh"]
    elif "category" in aliases.columns:
        aliases["category_alias"] = aliases["category"]
    else:
        aliases["category_alias"] = pd.NA

    return aliases[["product_id", "product_name_alias", "category_alias"]]


def _normalize_olist_orders(raw_orders: pd.DataFrame) -> pd.DataFrame:
    orders = raw_orders.rename(
        columns={
            "order_purchase_timestamp": "order_date",
            "order_estimated_delivery_date": "promised_delivery_date",
            "order_delivered_customer_date": "delivered_date",
        }
    ).copy()
    orders["channel"] = "olist"
    orders = _ensure_columns(
        orders,
        [
            "order_id",
            "customer_id",
            "order_status",
            "order_date",
            "promised_delivery_date",
            "delivered_date",
            "channel",
        ],
    )
    for column in ["order_date", "promised_delivery_date", "delivered_date"]:
        orders[column] = pd.to_datetime(orders[column], errors="coerce")
    return orders


def _normalize_olist_customers(raw_customers: pd.DataFrame) -> pd.DataFrame:
    customers = raw_customers.rename(
        columns={
            "customer_city": "city",
            "customer_state": "state",
        }
    ).copy()
    customers["signup_date"] = pd.NaT
    return _ensure_columns(
        customers,
        ["customer_id", "customer_unique_id", "city", "state", "signup_date"],
    )


def _normalize_olist_products(raw_products: pd.DataFrame, translation: pd.DataFrame, data_dir: Path) -> pd.DataFrame:
    products = raw_products.merge(translation, on="product_category_name", how="left")
    products["category_en"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("unknown")
    )
    generated_aliases = [
        _generated_product_alias(str(row["product_id"]), str(row["category_en"]))
        for _, row in products[["product_id", "category_en"]].iterrows()
    ]
    products["product_name"] = [alias for alias, _ in generated_aliases]
    products["category"] = [category for _, category in generated_aliases]

    aliases = _load_product_aliases(data_dir)
    if not aliases.empty:
        products = products.merge(aliases, on="product_id", how="left")
        products["product_name"] = products["product_name_alias"].fillna(products["product_name"])
        products["category"] = products["category_alias"].fillna(products["category"])

    return _ensure_columns(products, ["product_id", "product_name", "category"])


def _normalize_olist_order_items(raw_items: pd.DataFrame) -> pd.DataFrame:
    items = raw_items.rename(columns={"price": "unit_price"}).copy()
    items["quantity"] = 1
    items["discount"] = 0.0
    return _ensure_columns(
        items,
        [
            "order_item_id",
            "order_id",
            "product_id",
            "quantity",
            "unit_price",
            "discount",
            "freight_value",
            "seller_id",
        ],
    )


def _normalize_olist_reviews(raw_reviews: pd.DataFrame, order_items: pd.DataFrame) -> pd.DataFrame:
    reviews = raw_reviews.rename(
        columns={
            "review_comment_title": "review_title",
            "review_comment_message": "review_comment",
            "review_creation_date": "review_date",
        }
    ).copy()
    reviews["review_date"] = pd.to_datetime(reviews["review_date"], errors="coerce")
    review_products = order_items[["order_id", "product_id"]].drop_duplicates()
    reviews = reviews.merge(review_products, on="order_id", how="left")
    reviews["review_title"] = reviews["review_title"].fillna("")
    reviews["review_comment"] = reviews["review_comment"].fillna("")
    return _ensure_columns(
        reviews.drop_duplicates(subset=["review_id", "product_id"]),
        [
            "review_id",
            "order_id",
            "product_id",
            "review_score",
            "review_title",
            "review_comment",
            "review_date",
        ],
    )


def _normalize_olist_payments(raw_payments: pd.DataFrame) -> pd.DataFrame:
    payments = raw_payments.copy()
    payments["payment_id"] = (
        payments["order_id"].astype(str)
        + "-"
        + payments["payment_sequential"].astype(str)
    )
    payments["payment_status"] = "paid"
    payments = payments.rename(columns={"payment_value": "amount"})
    return _ensure_columns(
        payments,
        ["payment_id", "order_id", "payment_type", "amount", "payment_status"],
    )


def _derive_olist_inventory(order_items: pd.DataFrame) -> pd.DataFrame:
    units = (
        order_items.groupby("product_id", as_index=False)
        .agg(units_sold=("quantity", "sum"))
        .sort_values("units_sold", ascending=False)
    )
    if units.empty:
        return pd.DataFrame(columns=["product_id", "stock_qty", "reorder_point", "last_restock_date"])

    hashes = pd.util.hash_pandas_object(units["product_id"], index=False).astype("uint64")
    units["stock_qty"] = (hashes % 180 + 20).astype(int)
    units["reorder_point"] = 25
    units["last_restock_date"] = pd.NaT
    return units[["product_id", "stock_qty", "reorder_point", "last_restock_date"]]


def _normalize_olist_sellers(raw_sellers: pd.DataFrame) -> pd.DataFrame:
    return _ensure_columns(
        raw_sellers,
        ["seller_id", "seller_city", "seller_state"],
    )


def load_demo_data(
    data_dir: Path = DEMO_DATA_DIR,
    requested_source: str = "demo",
    missing_olist_files: tuple[str, ...] = (),
) -> DataStore:
    data_dir = Path(data_dir)
    _validate_tables(data_dir, DEMO_REQUIRED_TABLES)
    return DataStore(
        orders=_read_demo_csv(data_dir, "orders"),
        order_items=_read_demo_csv(data_dir, "order_items"),
        products=_read_demo_csv(data_dir, "products"),
        customers=_read_demo_csv(data_dir, "customers"),
        reviews=_read_demo_csv(data_dir, "reviews"),
        payments=_read_demo_csv(data_dir, "payments"),
        inventory=_read_demo_csv(data_dir, "inventory"),
        ads=_read_demo_csv(data_dir, "ads"),
        sellers=_empty_sellers(),
        source="demo",
        requested_source=requested_source,
        source_dir=data_dir,
        missing_olist_files=missing_olist_files,
    )


def load_olist_data(data_dir: Path = OLIST_DATA_DIR, requested_source: str = "olist") -> DataStore:
    data_dir = Path(data_dir)
    missing = list_missing_olist_files(data_dir)
    if missing:
        raise FileNotFoundError(f"Missing Olist CSV files: {', '.join(missing)}")

    raw_orders = _read_csv(data_dir / OLIST_FILES["orders"])
    raw_items = _read_csv(data_dir / OLIST_FILES["order_items"])
    raw_products = _read_csv(data_dir / OLIST_FILES["products"])
    raw_customers = _read_csv(data_dir / OLIST_FILES["customers"])
    raw_reviews = _read_csv(data_dir / OLIST_FILES["reviews"])
    raw_payments = _read_csv(data_dir / OLIST_FILES["payments"])
    raw_sellers = _read_csv(data_dir / OLIST_FILES["sellers"])
    translation = _load_category_translation(data_dir)

    order_items = _normalize_olist_order_items(raw_items)

    return DataStore(
        orders=_normalize_olist_orders(raw_orders),
        order_items=order_items,
        products=_normalize_olist_products(raw_products, translation, data_dir),
        customers=_normalize_olist_customers(raw_customers),
        reviews=_normalize_olist_reviews(raw_reviews, order_items),
        payments=_normalize_olist_payments(raw_payments),
        inventory=_derive_olist_inventory(order_items),
        ads=_empty_ads(),
        sellers=_normalize_olist_sellers(raw_sellers),
        source="olist",
        requested_source=requested_source,
        source_dir=data_dir,
        missing_olist_files=(),
    )


def load_dataset(source: DatasetSource = "auto") -> DataStore:
    if source not in {"auto", "olist", "demo"}:
        raise ValueError("source must be one of: auto, olist, demo")

    missing = list_missing_olist_files()
    if source in {"auto", "olist"} and not missing:
        return load_olist_data(requested_source=source)

    if source == "demo":
        return load_demo_data(requested_source=source, missing_olist_files=missing)

    return load_demo_data(requested_source=source, missing_olist_files=missing)


_store: DataStore | None = None
_lock = Lock()


def get_data() -> DataStore:
    global _store
    if _store is None:
        with _lock:
            if _store is None:
                _store = load_dataset("auto")
    return _store


def reload_dataset(source: DatasetSource = "auto") -> DataStore:
    global _store
    with _lock:
        _store = load_dataset(source)
    return _store


def dataset_status() -> dict[str, object]:
    return get_data().status()


def get_demo_data() -> DataStore:
    return get_data()


def reload_demo_data() -> DataStore:
    return reload_dataset("demo")
