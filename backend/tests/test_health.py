async def test_health_reports_db_ok(client) -> None:  # type: ignore[no-untyped-def]
    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "db": "ok"}
