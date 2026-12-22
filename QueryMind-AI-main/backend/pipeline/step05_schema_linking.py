"""Step 5: Schema Linking."""
import re
import time
from typing import Dict, Any, Tuple, List


# Semantic phrase-to-schema mapping dictionary
PHRASE_MAPPINGS = {
    # Customers
    r"\b(customer|customers|client|clients|buyer|buyers|user|users)\b": ("customers", "customers table"),
    r"\b(name|customer name|full name)\b": ("customers.name", "Customer Name"),
    r"\b(email|emails)\b": ("customers.email", "Customer Email"),
    r"\b(city|cities|location)\b": ("customers.city", "Customer City"),
    r"\b(state|states|region)\b": ("customers.state", "Customer State"),
    r"\b(signup|registered|signed up|joined)\b": ("customers.signup_date", "Signup Date"),

    # Products & Categories
    r"\b(product|products|item|items|goods)\b": ("products", "products table"),
    r"\b(product name|item name)\b": ("products.name", "Product Name"),
    r"\b(price|cost|rate|unit price)\b": ("products.price", "Product Price"),
    r"\b(stock|stocks|inventory|available)\b": ("products.stock", "Product Inventory Stock"),
    r"\b(category|categories|department)\b": ("categories", "categories table"),
    r"\b(category name)\b": ("categories.name", "Category Name"),

    # Orders & Revenue
    r"\b(order|orders|purchase|purchases)\b": ("orders", "orders table"),
    r"\b(order date|date|when|placed on)\b": ("orders.order_date", "Order Date"),
    r"\b(status|delivery status|state)\b": ("orders.status", "Order Status"),
    r"\b(payment|payment method|payment mode|upi|card|cod|netbanking)\b": ("orders.payment_method", "Payment Method"),
    r"\b(spent|spend|spending|total spent|revenue|sales|total sales|turnover|amount|total amount)\b": ("orders.total_amount", "Order Total Amount"),

    # Order Items
    r"\b(quantity|qty|units|count of items|items ordered)\b": ("order_items.quantity", "Purchased Quantity"),
    r"\b(item price|unit price)\b": ("order_items.unit_price", "Item Unit Price"),
}


def process_schema_linking(question: str, schema_info: Dict[str, Any]) -> Tuple[Dict[str, str], Dict[str, Any]]:
    """Link natural language tokens in the user question directly to database tables and columns."""
    start_time = time.time()
    q_lower = question.lower()
    links: Dict[str, str] = {}

    for pattern, (schema_element, label) in PHRASE_MAPPINGS.items():
        matches = re.findall(pattern, q_lower)
        for m in matches:
            links[m] = schema_element

    # Also check if any table name appears literally
    available_tables = schema_info.get("table_names", ["categories", "products", "customers", "orders", "order_items"])
    for tbl in available_tables:
        if tbl in q_lower:
            links[tbl] = tbl

    duration_ms = round((time.time() - start_time) * 1000, 2)
    summary = f"Linked {len(links)} phrase(s) to schema: {', '.join([f'{k} -> {v}' for k, v in list(links.items())[:3]])}"
    if len(links) > 3:
        summary += f" (+{len(links)-3} more)"

    step_trace = {
        "name": "Step 5: Schema Linking",
        "status": "success",
        "output_summary": summary,
        "duration_ms": duration_ms,
        "details": {
            "mapped_links_count": len(links),
            "mappings": links
        }
    }
    return links, step_trace
