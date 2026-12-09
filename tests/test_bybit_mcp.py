"""Testy konektora Bybit bez sieci: podstawiamy odpowiedzi w formacie API V5."""
import pytest

from bybit_mcp.client import BybitClient, BybitError


def fake(routes):
    calls = []

    def fetch(url):
        calls.append(url)
        for key, resp in routes.items():
            if key in url:
                return resp(url) if callable(resp) else resp
        raise AssertionError(f"nieoczekiwany URL {url}")
    fetch.calls = calls
    return fetch


def ok(result):
    return {"retCode": 0, "retMsg": "OK", "result": result}


def test_klines_sorted_ascending_and_interval_mapped():
    f = fake({"/v5/market/kline": ok({"list": [
        ["1796817600000", "48581.8", "50907.5", "48520.1", "50739.7", "3386.2", "1"],
        ["1796803200000", "48267.8", "49239.1", "47991.8", "48581.8", "2296.7", "1"]]})})
    k = BybitClient(fetch=f).klines("BTCUSDT", "4h", 2)
    assert k["t"] == [1796803200, 1796817600]
    assert k["c"] == [48581.8, 50739.7]
    assert "interval=240" in f.calls[0]


def test_unknown_interval_rejected():
    with pytest.raises(BybitError):
        BybitClient(fetch=fake({})).klines("BTCUSDT", "7h")


def test_ticker_parses_funding_and_oi():
    f = fake({"/v5/market/tickers": ok({"list": [{
        "symbol": "BTCUSDT", "lastPrice": "50000", "price24hPcnt": "0.0707",
        "highPrice24h": "51000", "lowPrice24h": "47000", "turnover24h": "1e9",
        "markPrice": "50001", "indexPrice": "49999", "fundingRate": "0.0001",
        "openInterest": "50000", "openInterestValue": "2.5e9", "nextFundingTime": "1796832000000"}]})})
    t = BybitClient(fetch=f).tickers("linear", "BTCUSDT")[0]
    assert t["funding_rate"] == 0.0001 and t["open_interest"] == 50000
    assert t["change_24h_pct"] == 7.07 and t["next_funding_t"] == 1796832000


def test_spot_ticker_has_no_funding_field():
    f = fake({"/v5/market/tickers": ok({"list": [{
        "symbol": "BTCUSDT", "lastPrice": "1", "price24hPcnt": "", "highPrice24h": "1",
        "lowPrice24h": "1", "turnover24h": "1"}]})})
    t = BybitClient(fetch=f).tickers("spot")[0]
    assert "funding_rate" not in t and t["change_24h_pct"] is None


def test_snapshot_reports_missing_symbols():
    f = fake({"/v5/market/tickers": ok({"list": [{
        "symbol": "BTCUSDT", "lastPrice": "1", "price24hPcnt": "0", "highPrice24h": "1",
        "lowPrice24h": "1", "turnover24h": "1", "fundingRate": "0"}]})})
    s = BybitClient(fetch=f).snapshot(["btcusdt", "ZECUSDT"])
    assert list(s["dane"]) == ["BTCUSDT"] and s["brak"] == ["ZECUSDT"]


def test_api_error_raises_with_message():
    f = fake({"/v5/market/funding": {"retCode": 10001, "retMsg": "params error", "result": {}}})
    with pytest.raises(BybitError, match="10001"):
        BybitClient(fetch=f, retries=0).funding_history("XXX")


def test_funding_not_for_spot():
    with pytest.raises(BybitError):
        BybitClient(fetch=fake({})).funding_history("BTCUSDT", category="spot")


def test_retries_transient_errors(monkeypatch):
    monkeypatch.setattr("bybit_mcp.client.time.sleep", lambda s: None)
    n = {"i": 0}

    def flaky(url):
        n["i"] += 1
        if n["i"] < 3:
            raise BybitError("timeout")
        return ok({"timeSecond": "1796830000"})
    assert BybitClient(fetch=flaky, retries=2).server_time() == 1796830000


def test_orderbook_imbalance():
    f = fake({"/v5/market/orderbook": ok({"ts": "1796830000000",
              "b": [["100", "3"], ["99", "1"]], "a": [["101", "1"], ["102", "1"]]})})
    o = BybitClient(fetch=f).orderbook_summary("BTCUSDT", 2)
    assert o["best_bid"] == 100 and o["best_ask"] == 101
    assert o["imbalance"] > 0  # więcej wartości po stronie bid


def test_no_trading_endpoints_exist():
    import inspect
    import bybit_mcp.client as c
    src = inspect.getsource(c)
    for forbidden in ("/v5/order", "/v5/position", "api_secret", "X-BAPI-SIGN"):
        assert forbidden not in src
