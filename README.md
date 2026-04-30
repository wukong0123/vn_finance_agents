# VN Finance Agent MVP

MVP he thong agent tra loi cau hoi cho nha dau tu tren thi truong tai chinh Viet Nam.

## Muc tieu

- Tra cuu thong tin doanh nghiep theo ticker.
- Lay du lieu lich su OHLCV theo khoang ngay.
- Tinh chi bao ky thuat co ban: SMA, RSI.
- Tong hop tin tuc, cham diem sentiment nhanh.
- Tong hop bao cao tai chinh va chi so quan trong.
- Sinh khuyen nghi co giai thich, uu tien toc do va chi phi thap.

## Kien truc

```text
+-----------------------+
| HTTP API / CLI Layer  |
+-----------+-----------+
            |
            v
+-----------------------+
| Deterministic Agent   |
| - intent router       |
| - tool orchestration  |
| - answer composer     |
+-----------+-----------+
            |
   +--------+--------+--------+--------+
   v                 v                 v
+--------+     +------------+     +-----------+
| Market |     | Research   |     | Advisor   |
| svc    |     | svc        |     | svc       |
+---+----+     +------+-----+     +-----+-----+
    |                 |                 |
    +-----------------+-----------------+
                      |
                      v
             +------------------+
             | Data Provider    |
             | - Mock provider  |
             | - Vnstock adapter|
             +------------------+
```

## Tai sao kien truc nay phu hop

- Nhanh: khong LLM-first; routing bang rule + domain service.
- Re: token: chi goi LLM sau nay neu can phan tich sau, MVP hien tai khong phu thuoc LLM.
- De mo rong: doi provider, them cache, them worker bat dong bo ma khong doi API contract.
- An toan: tach ro data retrieval va recommendation, co disclaimer.

## Cau truc source

- `vn_finance_agent/models.py`: domain models.
- `vn_finance_agent/providers/`: adapter du lieu.
- `vn_finance_agent/services/`: market, research, advisor, agent.
- `vn_finance_agent/api/server.py`: HTTP server JSON.
- `tests/`: test unit.

## Chay nhanh

```powershell
cd c:\Users\khanh\OneDrive\Documents\code\Projects\vn_finance_agent
python -m vn_finance_agent
```

Mac dinh app chay o `http://127.0.0.1:8080` voi che do `auto`.

- Neu `vnstock` da cai va truy cap duoc, app uu tien dung du lieu that.
- Neu `vnstock` chua san sang, app tu dong fallback sang `mock`.

- `GET /` tra ve web UI de tra cuu nhanh.
- API van duoc giu nguyen de tich hop backend/backend hoac frontend rieng.

## API chinh

- `GET /health`
- `GET /company/FPT`
- `GET /prices/FPT?start=2026-01-01&end=2026-03-31`
- `GET /indicators/FPT?start=2026-01-01&end=2026-03-31&sma=20&rsi=14`
- `GET /news/FPT?limit=5`
- `GET /financials/FPT?period=quarter`
- `POST /advisor/report`
- `POST /agent/answer`

## Vi du payload

```json
{
  "ticker": "FPT",
  "question": "Danh gia nhanh FPT trong 3 thang gan nhat",
  "start": "2026-01-01",
  "end": "2026-03-31",
  "window_size": 14
}
```

## Dung du lieu that voi vnstock

1. Cai them package:

```powershell
pip install vnstock
```

2. Bat adapter that:

```powershell
$env:VN_AGENT_PROVIDER="vnstock"
python -m vn_finance_agent
```

## Lo trinh nang cap de production

1. Bo sung Redis cache + persisted snapshots.
2. Them queue de preload gia, news, BCTC cho watchlist.
3. Them ranking engine va portfolio constraints.
4. Them LLM summarizer co retrieval budget/guardrails.
5. Them observability: metrics, tracing, data freshness SLAs.
