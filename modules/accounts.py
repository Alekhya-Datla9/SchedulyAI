"""Browser-owned demo accounts. No database or server-side account files."""
import hashlib, secrets, hmac, re

def digest(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def register(users,username,password,name,email,mode,goal):
    username=username.strip().lower()
    if not re.fullmatch(r'[a-z0-9_]{3,40}',username) or not 10<=len(password)<=128 or not name.strip() or '@' not in email:
        raise ValueError('Use a valid username, email, name and password of 10–128 characters.')
    if username in users: raise ValueError('Username already exists.')
    salt=secrets.token_hex(16)
    users[username]=dict(name=name.strip(),email=email.strip(),mode=mode,goal=goal,salt=salt,digest=digest(password,salt),state=None)

def login(users,username,password):
    row=users.get(username.strip().lower())
    if not row or len(password)>128: return False
    return hmac.compare_digest(digest(password,row['salt']),row['digest'])
