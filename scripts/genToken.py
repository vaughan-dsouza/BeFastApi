import secrets

access_secret = secrets.token_urlsafe(64)
refresh_secret = secrets.token_urlsafe(64)

print("ACCESS_TOKEN_SECRET=", access_secret)
print("REFRESH_TOKEN_SECRET=", refresh_secret)