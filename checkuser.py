from database import get_connection

def check_user(username, password):
    conn = get_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username=? AND password=?",
        (username, password)
    ).fetchone()
    conn.close()
    return user

def register_user(username, password):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users(username,password,role) VALUES(?,?,?)",
            (username, password, "user")
        )
        conn.commit()
        return True, "Registration successful."
    except Exception:
        return False, "Username already exists."
    finally:
        conn.close()
