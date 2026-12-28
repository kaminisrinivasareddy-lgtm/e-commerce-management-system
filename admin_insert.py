from database import get_connection

def add_product(name, price, stock):
    conn = get_connection()
    conn.execute("INSERT INTO products(name,price,stock) VALUES(?,?,?)",
                 (name, price, stock))
    conn.commit()
    conn.close()

def update_product(product_id, name, price, stock):
    conn = get_connection()
    conn.execute("UPDATE products SET name=?,price=?,stock=? WHERE id=?",
                 (name, price, stock, product_id))
    conn.commit()
    conn.close()

def delete_product(product_id):
    conn = get_connection()
    conn.execute("DELETE FROM products WHERE id=?", (product_id,))
    conn.commit()
    conn.close()
