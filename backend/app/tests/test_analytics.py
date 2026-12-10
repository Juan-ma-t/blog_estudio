from datetime import date

from app.modules.analytics.service import (
    compute_daily_visitor_hash,
    extract_external_referrer_host,
    is_bot_user_agent,
)


def test_bot_user_agent_detection() -> None:
    assert is_bot_user_agent("") is True
    assert is_bot_user_agent("Googlebot/2.1 (+http://www.google.com/bot.html)") is True
    assert is_bot_user_agent("curl/8.5.0") is True
    assert is_bot_user_agent("Mozilla/5.0 (compatible; UptimeRobot/2.0)") is True
    assert (
        is_bot_user_agent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        is False
    )


def test_daily_visitor_hash_rotates_by_day_and_is_anonymous() -> None:
    h1 = compute_daily_visitor_hash(
        ip="203.0.113.10",
        user_agent="Mozilla/5.0 Chrome/131",
        day=date(2026, 12, 10),
        secret_salt="secret-key",
    )
    h2 = compute_daily_visitor_hash(
        ip="203.0.113.10",
        user_agent="Mozilla/5.0 Chrome/131",
        day=date(2026, 12, 10),
        secret_salt="secret-key",
    )
    h3 = compute_daily_visitor_hash(
        ip="203.0.113.10",
        user_agent="Mozilla/5.0 Chrome/131",
        day=date(2026, 12, 11),
        secret_salt="secret-key",
    )
    assert h1 == h2
    assert h1 != h3
    assert len(h1) == 32
    assert "203.0.113.10" not in h1


def test_external_referrer_host_filters_own_domain() -> None:
    site = "https://blog-estudios-backend.onrender.com"
    assert extract_external_referrer_host(None, site_url=site) is None
    assert (
        extract_external_referrer_host(
            "https://blog-estudios-backend.onrender.com/blog",
            site_url=site,
        )
        is None
    )
    assert (
        extract_external_referrer_host(
            "https://www.google.com/search?q=regresion+lineal",
            site_url=site,
        )
        == "google.com"
    )
    assert (
        extract_external_referrer_host(
            "https://github.com/Juan-ma-t/blog_estudio",
            site_url=site,
        )
        == "github.com"
    )
