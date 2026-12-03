import os, time, uuid, hmac, hashlib, base64, json
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime, timezone

key = os.environ["DNSE_KEY"].strip()
secret = os.environ["DNSE_SECRET"].strip()

path = "/price/ohlc"
failed = False

for symbol, asset_type in [
    ("VNINDEX", "INDEX"),
    ("FPT", "STOCK")
]:
    now = int(time.time())

    query = urllib.parse.urlencode({
        "symbol": symbol,
        "type": asset_type,
        "resolution": "1D",
        "from": now - 86400 * 3650,
        "to": now
    })

    url = "https://openapi.dnse.com.vn" + path + "?" + query

    date = datetime.now(timezone.utc).strftime(
        "%a, %d %b %Y %H:%M:%S +0000"
    )
    nonce = uuid.uuid4().hex

    signing = (
        f"(request-target): get {path}\n"
        f"x-aux-date: {date}\n"
        f"nonce: {nonce}"
    )

    digest = hmac.new(
        secret.encode(),
        signing.encode(),
        hashlib.sha256
    ).digest()

    signature = urllib.parse.quote(
        base64.b64encode(digest).decode(),
        safe=""
    )

    header = (
        f'Signature keyId="{key}",'
        f'algorithm="hmac-sha256",'
        f'headers="(request-target) x-aux-date",'
        f'signature="{signature}",'
        f'nonce="{nonce}"'
    )

    req = urllib.request.Request(url, headers={
        "X-API-Key": key,
        "Date": date,
        "X-Aux-Date": date,
        "X-Signature": header,
        "version": "2026-07-23"
    })

    print(f"\n===== {symbol} =====", flush=True)

    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print("HTTP:", r.status)

            d = json.loads(r.read())
            t = d.get("t", [])

            print("So nen:", len(t))

            if t:
                print("Cu nhat:",
                      datetime.fromtimestamp(min(t), timezone.utc))
                print("Moi nhat:",
                      datetime.fromtimestamp(max(t), timezone.utc))
                print("Gia dong cua:",
                      d["c"][t.index(max(t))])
            else:
                print("Khong co du lieu")
                failed = True

    except urllib.error.HTTPError as e:
        print("HTTP:", e.code)
        failed = True

    except Exception as e:
        print("Loi:", type(e).__name__, str(e))
        failed = True

    time.sleep(2)

if failed:
    raise SystemExit(1)

