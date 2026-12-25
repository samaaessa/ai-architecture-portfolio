"""Stand-ins for the company's Orders System and CRM. All data is made up."""

ORDERS = {
    "1001": {"customer_id": "C1", "item": "Running shoes", "item_ar": "حذاء رياضي", "status": "Delivered 5 days ago", "price": "1,450 EGP"},
    "1002": {"customer_id": "C2", "item": "Phone", "item_ar": "هاتف", "status": "Delivered 3 days ago", "price": "2,100 SAR"},
    "1003": {"customer_id": "C1", "item": "Backpack", "item_ar": "حقيبة ظهر", "status": "On the way", "price": "800 EGP"},
}
CRM = {
    "C1": {"name": "Mona", "country": "EG", "language": "ar", "customer_since": 2023},
    "C2": {"name": "Faisal", "country": "SA", "language": "ar", "customer_since": 2025},
}


def get_my_order(customer_id, order_id):
    """Read-only tool. customer_id comes from the login session, never from the chat."""
    order = ORDERS.get(order_id)
    return {"order_id": order_id, **order} if order and order["customer_id"] == customer_id else None


def my_orders(customer_id, language):
    """Short list of the logged-in customer's own orders, such as '1001 (Running shoes)'."""
    name, comma = ("item_ar", "، ") if language == "ar" else ("item", ", ")
    return comma.join(f"{number} ({o[name]})" for number, o in ORDERS.items() if o["customer_id"] == customer_id)


def get_profile(customer_id):
    return CRM[customer_id]
