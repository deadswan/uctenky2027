import hashlib

password = ""

print( hashlib.sha256(password.encode()).hexdigest())