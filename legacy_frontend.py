import streamlit as st
from database import create_tables
from checkuser import check_user, register_user
from admin_insert import add_product, update_product, delete_product
from main import (get_products,add_to_cart,get_cart,remove_from_cart,place_order,
                  pay_order,get_user_orders,get_all_orders,change_order_status,STATUSES)

create_tables()
st.set_page_config(page_title="E-Commerce Order Management System", page_icon="🛒")
st.title("🛒 E-Commerce Order Management System")

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    tab1, tab2 = st.tabs(["Login","Register"])
    with tab1:
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            u = check_user(username,password)
            if u:
                st.session_state.user = dict(u); st.rerun()
            else:
                st.error("Invalid username or password.")
    with tab2:
        u = st.text_input("New Username")
        p = st.text_input("New Password", type="password")
        if st.button("Register"):
            if u and p:
                ok,msg = register_user(u,p)
                st.success(msg) if ok else st.error(msg)
            else: st.warning("Enter username and password.")
    st.info("User login: user / user123")
    st.info("Admin login: admin / admin123")
    st.stop()

user = st.session_state.user
st.sidebar.write(f"Logged in: **{user['username']}**")
if st.sidebar.button("Logout"):
    st.session_state.user=None; st.rerun()

if user["role"]=="admin":
    menu = st.sidebar.radio("Menu",["Products","Add Product","Manage Products","Orders"])
else:
    menu = st.sidebar.radio("Menu",["Products","Cart","My Orders"])

if menu=="Products":
    st.header("Products")
    for p in get_products():
        c1,c2,c3,c4 = st.columns([3,1,1,2])
        c1.write(f"**{p['name']}**")
        c2.write(f"₹{p['price']:.2f}")
        c3.write(f"Stock: {p['stock']}")
        if user["role"]=="user" and p["stock"]>0:
            q=c4.number_input("Qty",1,p["stock"],1,key=f"q{p['id']}")
            if c4.button("Add to Cart",key=f"a{p['id']}"):
                ok,msg=add_to_cart(user["id"],p["id"],q)
                st.success(msg) if ok else st.error(msg)

elif menu=="Cart":
    st.header("My Cart")
    cart=get_cart(user["id"])
    if not cart: st.info("Cart is empty.")
    else:
        total=0
        for x in cart:
            c1,c2,c3=st.columns([3,2,1])
            c1.write(x["name"]); c2.write(f"{x['quantity']} x ₹{x['price']:.2f}")
            c3.write(f"₹{x['subtotal']:.2f}")
            total+=x["subtotal"]
            if st.button("Remove",key=f"r{x['id']}"):
                remove_from_cart(x["id"],user["id"]); st.rerun()
        st.subheader(f"Total: ₹{total:.2f}")
        if st.button("Place Order"):
            oid,msg=place_order(user["id"])
            st.success(f"{msg} Order ID: {oid}") if oid else st.error(msg)

elif menu=="My Orders":
    st.header("📦 My Orders")
    st.caption("Order progress: Cart → Order Placed → Payment Status → Packed → Shipped → Delivered")
    orders = get_user_orders(user["id"])
    if not orders:
        st.info("No orders found.")
    for o in orders:
        st.subheader(f"Order #{o['id']} — ₹{o['total_amount']:.2f}")
        cols = st.columns(6)
        stages = [
            ("🛒 Cart", True),
            ("📋 Order Placed", True),
            (f"💳 {o['payment_status']}", o['payment_status'] == "Paid"),
            ("📦 Packed", o['status'] in ["Packed","Shipped","Delivered"]),
            ("🚚 Shipped", o['status'] in ["Shipped","Delivered"]),
            ("🏠 Delivered", o['status'] == "Delivered")
        ]
        for col, (label, done) in zip(cols, stages):
            if done:
                col.success(label)
            else:
                col.info(label)
        if o["payment_status"] == "Payment Pending":
            if st.button("Pay Now", key=f"pay{o['id']}"):
                ok,msg=pay_order(o["id"],user["id"])
                st.success(msg) if ok else st.error(msg)
                if ok: st.rerun()
        elif o["status"] == "Paid":
            st.info("Payment completed. Waiting for admin to pack the order.")
        st.divider()

elif menu=="Add Product":
    st.header("Add Product")
    n=st.text_input("Product Name")
    p=st.number_input("Price",min_value=0.0)
    s=st.number_input("Stock",min_value=0)
    if st.button("Add Product"):
        add_product(n,p,s); st.success("Product added."); st.rerun()

elif menu=="Manage Products":
    st.header("Manage Products")
    for p in get_products():
        with st.expander(p["name"]):
            n=st.text_input("Name",p["name"],key=f"n{p['id']}")
            pr=st.number_input("Price",float(p["price"]),min_value=0.0,key=f"p{p['id']}")
            s=st.number_input("Stock",int(p["stock"]),min_value=0,key=f"s{p['id']}")
            if st.button("Update",key=f"u{p['id']}"):
                update_product(p["id"],n,pr,s); st.rerun()
            if st.button("Delete",key=f"d{p['id']}"):
                delete_product(p["id"]); st.rerun()

elif menu=="Orders":
    st.header("📋 All Orders")
    st.caption("Admin controls: Paid → Pack → Ship → Deliver")
    for o in get_all_orders():
        st.subheader(f"Order #{o['id']} — {o['username']} — ₹{o['total_amount']:.2f}")
        cols = st.columns(6)
        cols[0].success("🛒 Cart")
        cols[1].success("📋 Order Placed")
        if o["payment_status"] == "Paid":
            cols[2].success("💳 Paid")
        else:
            cols[2].warning("💳 Payment Pending")

        packed_done = o["status"] in ["Packed","Shipped","Delivered"]
        shipped_done = o["status"] in ["Shipped","Delivered"]
        delivered_done = o["status"] == "Delivered"

        if packed_done:
            cols[3].success("📦 Packed")
        elif o["payment_status"] == "Paid":
            if cols[3].button("Pack", key=f"pack{o['id']}"):
                ok,msg=change_order_status(o["id"],"Packed")
                st.success(msg) if ok else st.error(msg)
                st.rerun()
        else:
            cols[3].info("📦 Packed")

        if shipped_done:
            cols[4].success("🚚 Shipped")
        elif packed_done:
            if cols[4].button("Ship", key=f"ship{o['id']}"):
                ok,msg=change_order_status(o["id"],"Shipped")
                st.success(msg) if ok else st.error(msg)
                st.rerun()
        else:
            cols[4].info("🚚 Shipped")

        if delivered_done:
            cols[5].success("🏠 Delivered")
        elif shipped_done:
            if cols[5].button("Deliver", key=f"deliver{o['id']}"):
                ok,msg=change_order_status(o["id"],"Delivered")
                st.success(msg) if ok else st.error(msg)
                st.rerun()
        else:
            cols[5].info("🏠 Delivered")
        st.divider()

