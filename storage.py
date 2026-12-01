import sqlite3, hashlib, secrets, hmac, json, os
DB=os.environ.get('LIFEOPT_DB','lifeopt.db')
def connect():
    c=sqlite3.connect(DB); c.execute('CREATE TABLE IF NOT EXISTS users (name TEXT PRIMARY KEY, salt TEXT, password TEXT, data TEXT)'); return c
def digest(password,salt): return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
def register(name,password):
    if not name.strip() or len(password)<10: return False
    salt=secrets.token_hex(16)
    try:
        with connect() as c: c.execute('INSERT INTO users VALUES (?,?,?,?)',(name,salt,digest(password,salt),'{}'))
        return True
    except sqlite3.IntegrityError: return False
def login(name,password):
    with connect() as c: row=c.execute('SELECT salt,password FROM users WHERE name=?',(name,)).fetchone()
    return bool(row and hmac.compare_digest(row[1],digest(password,row[0])))
def load(name):
    with connect() as c: return json.loads(c.execute('SELECT data FROM users WHERE name=?',(name,)).fetchone()[0])
def save(name,data):
    with connect() as c: c.execute('UPDATE users SET data=? WHERE name=?',(json.dumps(data,ensure_ascii=False),name))
