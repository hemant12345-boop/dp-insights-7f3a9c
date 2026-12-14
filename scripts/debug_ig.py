import os, json, urllib.request, urllib.parse, urllib.error
G = "https://graph.facebook.com/v23.0"
tok = os.environ["IG_SYSTEM_TOKEN"].strip()

def get(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(urllib.request.Request(full, headers={"User-Agent": "dbg"}), timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try: return {"__error__": json.loads(e.read().decode())}
        except Exception: return {"__error__": str(e)}
    except Exception as e:
        return {"__error__": str(e)}

stored = "17841446163376031"   # bailey.sellwithai (failing)
working = "17841433437340614"  # baileyvann.ai (works)

print("== 1. direct read of stored sellwithai id ==")
print(json.dumps(get(f"{G}/{stored}", {"fields": "username,followers_count,media_count", "access_token": tok}), indent=1))

print("\n== 2. business_discovery for bailey.sellwithai via a working id ==")
print(json.dumps(get(f"{G}/{working}", {"fields": "business_discovery.username(bailey.sellwithai){id,username,followers_count,media_count}", "access_token": tok}), indent=1))

print("\n== 3. pages + linked IG accounts this token can see ==")
print(json.dumps(get(f"{G}/me/accounts", {"fields": "name,instagram_business_account{id,username}", "limit": 50, "access_token": tok}), indent=1))
