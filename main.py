from database import get_connection

STATUSES = ["Order Placed", "Payment Pending", "Paid", "Packed", "Shipped", "Delivered"]

def get_products():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()
    return rows

def add_to_cart(user_id, product_id, quantity):
    conn = get_connection()
    p = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
    if not p:
        conn.close(); return False, "Product not found."
    if quantity <= 0 or quantity > p["stock"]:
        conn.close(); return False, "Invalid quantity or insufficient stock."
    old = conn.execute("SELECT * FROM cart WHERE user_id=? AND product_id=?",
                       (user_id, product_id)).fetchone()
    if old:
        new_qty = old["quantity"] + quantity
        if new_qty > p["stock"]:
            conn.close(); return False, "Requested quantity exceeds stock."
        conn.execute("UPDATE cart SET quantity=? WHERE id=?", (new_qty, old["id"]))
    else:
        conn.execute("INSERT INTO cart(user_id,product_id,quantity) VALUES(?,?,?)",
                     (user_id, product_id, quantity))
    conn.commit(); conn.close()
    return True, "Product added to cart."

def get_cart(user_id):
    conn = get_connection()
    rows = conn.execute('''SELECT c.id,c.product_id,p.name,p.price,c.quantity,
                          p.price*c.quantity AS subtotal
                          FROM cart c JOIN products p ON c.product_id=p.id
                          WHERE c.user_id=?''', (user_id,)).fetchall()
    conn.close(); return rows

def remove_from_cart(cart_id, user_id):
    conn = get_connection()
    conn.execute("DELETE FROM cart WHERE id=? AND user_id=?", (cart_id,user_id))
    conn.commit(); conn.close()

def place_order(user_id):
    conn = get_connection()
    items = conn.execute('''SELECT c.product_id,c.quantity,p.price,p.stock
                            FROM cart c JOIN products p ON c.product_id=p.id
                            WHERE c.user_id=?''', (user_id,)).fetchall()
    if not items:
        conn.close(); return None, "Cart is empty."
    for x in items:
        if x["quantity"] > x["stock"]:
            conn.close(); return None, "Insufficient stock."
    total = sum(x["price"]*x["quantity"] for x in items)
    cur = conn.cursor()
    cur.execute("INSERT INTO orders(user_id,total_amount,status) VALUES(?,?,?)",
                (user_id,total,"Order Placed"))
    order_id = cur.lastrowid
    for x in items:
        cur.execute("INSERT INTO order_items(order_id,product_id,quantity,price) VALUES(?,?,?,?)",
                    (order_id,x["product_id"],x["quantity"],x["price"]))
        cur.execute("UPDATE products SET stock=stock-? WHERE id=?",
                    (x["quantity"],x["product_id"]))
    cur.execute("INSERT INTO payments(order_id,amount,payment_status) VALUES(?,?,?)",
                (order_id,total,"Payment Pending"))
    cur.execute("DELETE FROM cart WHERE user_id=?", (user_id,))
    conn.commit(); conn.close()
    return order_id, "Order placed successfully."

def pay_order(order_id, user_id):
    conn = get_connection()
    order = conn.execute("SELECT * FROM orders WHERE id=? AND user_id=?",
                         (order_id,user_id)).fetchone()
    if not order:
        conn.close(); return False, "Order not found."
    conn.execute("UPDATE payments SET payment_status='Paid' WHERE order_id=?", (order_id,))
    conn.execute("UPDATE orders SET status='Paid' WHERE id=?", (order_id,))
    conn.commit(); conn.close()
    return True, "Payment successful."

def get_user_orders(user_id):
    conn = get_connection()
    rows = conn.execute('''SELECT o.id,o.total_amount,o.status,p.payment_status
                           FROM orders o LEFT JOIN payments p ON o.id=p.order_id
                           WHERE o.user_id=? ORDER BY o.id DESC''', (user_id,)).fetchall()
    conn.close(); return rows

def get_all_orders():
    conn = get_connection()
    rows = conn.execute('''SELECT o.id,u.username,o.total_amount,o.status,p.payment_status
                           FROM orders o JOIN users u ON o.user_id=u.id
                           LEFT JOIN payments p ON o.id=p.order_id
                           ORDER BY o.id DESC''').fetchall()
    conn.close(); return rows

def change_order_status(order_id, status):
    if status not in STATUSES:
        return False, "Invalid status."
    conn = get_connection()
    row = conn.execute("SELECT o.status,p.payment_status FROM orders o LEFT JOIN payments p ON o.id=p.order_id WHERE o.id=?", (order_id,)).fetchone()
    if not row:
        conn.close(); return False, "Order not found."
    current = row["status"]
    if status == "Paid":
        if row["payment_status"] != "Paid":
            conn.close(); return False, "Complete payment first."
        conn.execute("UPDATE orders SET status='Paid' WHERE id=?", (order_id,))
    else:
        order_index = {name:i for i,name in enumerate(STATUSES)}
        if status == "Payment Pending":
            conn.close(); return False, "Payment Pending is created automatically when the order is placed."
        if status in ("Packed", "Shipped", "Delivered"):
            required = {"Packed":"Paid", "Shipped":"Packed", "Delivered":"Shipped"}[status]
            if current != required:
                conn.close(); return False, f"You must reach {required} before {status}."
            conn.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
        elif status == "Order Placed":
            conn.close(); return False, "Order Placed is created automatically."
    conn.commit(); conn.close()
    return True, f"Order status changed to {status}."
