from pydantic import BaseModel


class DailyViewPoint(BaseModel):
    date: str
    views: int
    unique_visitors: int


class TopPostViews(BaseModel):
    post_id: int
    title: str
    slug: str
    views: int


class TopReferrer(BaseModel):
    host: str
    views: int


class AnalyticsSummaryRead(BaseModel):
    days: int
    total_views: int
    views_today: int
    views_last_7_days: int
    views_period: int
    unique_visitors_period: int
    daily_views: list[DailyViewPoint]
    top_posts: list[TopPostViews]
    top_referrers: list[TopReferrer]
    cloudflare_enabled: bool
