from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import logging
import re
from urllib.parse import urlparse

from fastapi import Request
from sqlalchemy import Date, cast, desc, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.analytics.models import PageView
from app.modules.analytics.schemas import (
    AnalyticsSummaryRead,
    DailyViewPoint,
    TopPostViews,
    TopReferrer,
)
from app.modules.posts.models import Post

logger = logging.getLogger(__name__)

# Patrones comunes de bots, rastreadores y monitores que no son lectores humanos
_BOT_UA_RE = re.compile(
    r"(bot|crawl|spider|slurp|mediapartners|bingpreview|facebookexternalhit|"
    r"whatsapp|telegrambot|twitterbot|linkedinbot|discordbot|slackbot|"
    r"applebot|duckduckbot|yandex|baiduspider|semrush|ahrefs|mj12bot|"
    r"lighthouse|pagespeed|gtmetrix|pingdom|uptimerobot|statuscake|"
    r"headlesschrome|phantomjs|puppeteer|playwright|selenium|"
    r"curl/|wget/|python-requests|python-urllib|httpx|aiohttp|go-http-client|render/)",
    re.IGNORECASE,
)


def is_bot_user_agent(user_agent: str | None) -> bool:
    """Devuelve True si el User-Agent corresponde a un bot o monitor automático."""
    if not user_agent or not user_agent.strip():
        return True
    return bool(_BOT_UA_RE.search(user_agent))


def extract_client_ip(request: Request) -> str:
    """Obtiene la IP real detrás de proxy (Render/Cloudflare) solo para calcular el hash diario."""
    cf_ip = request.headers.get("cf-connecting-ip")
    if cf_ip and cf_ip.strip():
        return cf_ip.strip()
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        first_ip = forwarded_for.split(",", 1)[0].strip()
        if first_ip:
            return first_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def compute_daily_visitor_hash(
    *,
    ip: str,
    user_agent: str,
    day: date,
    secret_salt: str,
) -> str:
    """Hash irreversible diario (no guarda IP ni cookies) para estimar visitantes únicos."""
    raw = f"{day.isoformat()}|{ip}|{user_agent}|{secret_salt}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def extract_external_referrer_host(
    referer_header: str | None,
    *,
    site_url: str,
) -> str | None:
    """Extrae únicamente el dominio externo de origen (ignora tráfico interno del propio blog)."""
    if not referer_header or not referer_header.strip():
        return None
    try:
        parsed = urlparse(referer_header.strip())
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None

    host = parsed.netloc.lower().split(":", 1)[0]
    if host.startswith("www."):
        host = host[4:]

    own_host = urlparse(site_url).netloc.lower().split(":", 1)[0]
    if own_host.startswith("www."):
        own_host = own_host[4:]

    if not host or host == own_host or host in {"localhost", "127.0.0.1"}:
        return None
    return host[:255]


def record_page_view(
    db: Session,
    *,
    request: Request,
    path: str,
    post_id: int | None = None,
) -> bool:
    """Registra una visita humana de forma segura (nunca interrumpe la carga de la página)."""
    if request.method.upper() != "GET":
        return False

    user_agent = request.headers.get("user-agent", "")
    if is_bot_user_agent(user_agent):
        return False

    settings = get_settings()
    now_utc = datetime.now(timezone.utc)
    visitor_hash = compute_daily_visitor_hash(
        ip=extract_client_ip(request),
        user_agent=user_agent,
        day=now_utc.date(),
        secret_salt=settings.jwt_secret_key,
    )
    referrer_host = extract_external_referrer_host(
        request.headers.get("referer"),
        site_url=settings.site_url,
    )
    clean_path = (path.strip() or "/")[:255]

    try:
        view = PageView(
            path=clean_path,
            post_id=post_id,
            visitor_hash=visitor_hash,
            referrer_host=referrer_host,
            viewed_at=now_utc,
        )
        db.add(view)
        db.commit()
        return True
    except SQLAlchemyError as exc:
        db.rollback()
        logger.warning("No se pudo registrar visita para %s: %s", clean_path, exc)
        return False


def get_analytics_summary(db: Session, *, days: int = 30) -> AnalyticsSummaryRead:
    """Calcula métricas de visitas, serie diaria, artículos más leídos y fuentes de tráfico."""
    settings = get_settings()
    now_utc = datetime.now(timezone.utc)
    today = now_utc.date()
    start_today = datetime(today.year, today.month, today.day, tzinfo=timezone.utc)
    start_7d = start_today - timedelta(days=6)
    start_period = start_today - timedelta(days=days - 1)

    total_views = db.scalar(select(func.count(PageView.id))) or 0
    views_today = (
        db.scalar(
            select(func.count(PageView.id)).where(PageView.viewed_at >= start_today)
        )
        or 0
    )
    views_last_7_days = (
        db.scalar(select(func.count(PageView.id)).where(PageView.viewed_at >= start_7d))
        or 0
    )
    views_period = (
        db.scalar(
            select(func.count(PageView.id)).where(PageView.viewed_at >= start_period)
        )
        or 0
    )
    unique_visitors_period = (
        db.scalar(
            select(func.count(func.distinct(PageView.visitor_hash))).where(
                PageView.viewed_at >= start_period
            )
        )
        or 0
    )

    # Serie diaria rellenando días sin visitas con 0 para graficar limpio en Flutter
    day_expr = cast(PageView.viewed_at, Date)
    daily_rows = db.execute(
        select(
            day_expr.label("day"),
            func.count(PageView.id).label("views"),
            func.count(func.distinct(PageView.visitor_hash)).label("uniques"),
        )
        .where(PageView.viewed_at >= start_period)
        .group_by(day_expr)
        .order_by(day_expr)
    ).all()
    daily_map: dict[date, tuple[int, int]] = {
        row.day: (int(row.views), int(row.uniques)) for row in daily_rows
    }

    daily_views: list[DailyViewPoint] = []
    for offset in range(days):
        current_day = start_period.date() + timedelta(days=offset)
        views_count, uniques_count = daily_map.get(current_day, (0, 0))
        daily_views.append(
            DailyViewPoint(
                date=current_day.isoformat(),
                views=views_count,
                unique_visitors=uniques_count,
            )
        )

    # Top 10 artículos más leídos en el periodo seleccionado
    top_post_rows = db.execute(
        select(
            Post.id.label("post_id"),
            Post.title.label("title"),
            Post.slug.label("slug"),
            func.count(PageView.id).label("views"),
        )
        .join(Post, Post.id == PageView.post_id)
        .where(PageView.viewed_at >= start_period)
        .group_by(Post.id, Post.title, Post.slug)
        .order_by(desc("views"), Post.title)
        .limit(10)
    ).all()
    top_posts = [
        TopPostViews(
            post_id=int(row.post_id),
            title=row.title,
            slug=row.slug,
            views=int(row.views),
        )
        for row in top_post_rows
    ]

    # Top 8 dominios de origen externos en el periodo
    referrer_rows = db.execute(
        select(
            PageView.referrer_host.label("host"),
            func.count(PageView.id).label("views"),
        )
        .where(
            PageView.viewed_at >= start_period,
            PageView.referrer_host.is_not(None),
        )
        .group_by(PageView.referrer_host)
        .order_by(desc("views"), PageView.referrer_host)
        .limit(8)
    ).all()
    top_referrers = [
        TopReferrer(host=row.host, views=int(row.views))
        for row in referrer_rows
        if row.host
    ]

    return AnalyticsSummaryRead(
        days=days,
        total_views=int(total_views),
        views_today=int(views_today),
        views_last_7_days=int(views_last_7_days),
        views_period=int(views_period),
        unique_visitors_period=int(unique_visitors_period),
        daily_views=daily_views,
        top_posts=top_posts,
        top_referrers=top_referrers,
        cloudflare_enabled=settings.cloudflare_web_analytics_enabled,
    )
