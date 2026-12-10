class DailyViewPoint {
  const DailyViewPoint({
    required this.date,
    required this.views,
    required this.uniqueVisitors,
  });

  final String date;
  final int views;
  final int uniqueVisitors;

  factory DailyViewPoint.fromJson(Map<String, dynamic> json) {
    return DailyViewPoint(
      date: json['date'] as String? ?? '',
      views: (json['views'] as num?)?.toInt() ?? 0,
      uniqueVisitors: (json['unique_visitors'] as num?)?.toInt() ?? 0,
    );
  }
}

class TopPostViews {
  const TopPostViews({
    required this.postId,
    required this.title,
    required this.slug,
    required this.views,
  });

  final int postId;
  final String title;
  final String slug;
  final int views;

  factory TopPostViews.fromJson(Map<String, dynamic> json) {
    return TopPostViews(
      postId: (json['post_id'] as num?)?.toInt() ?? 0,
      title: json['title'] as String? ?? '',
      slug: json['slug'] as String? ?? '',
      views: (json['views'] as num?)?.toInt() ?? 0,
    );
  }
}

class TopReferrer {
  const TopReferrer({
    required this.host,
    required this.views,
  });

  final String host;
  final int views;

  factory TopReferrer.fromJson(Map<String, dynamic> json) {
    return TopReferrer(
      host: json['host'] as String? ?? '',
      views: (json['views'] as num?)?.toInt() ?? 0,
    );
  }
}

class AnalyticsSummary {
  const AnalyticsSummary({
    required this.days,
    required this.totalViews,
    required this.viewsToday,
    required this.viewsLast7Days,
    required this.viewsPeriod,
    required this.uniqueVisitorsPeriod,
    required this.dailyViews,
    required this.topPosts,
    required this.topReferrers,
    required this.cloudflareEnabled,
  });

  final int days;
  final int totalViews;
  final int viewsToday;
  final int viewsLast7Days;
  final int viewsPeriod;
  final int uniqueVisitorsPeriod;
  final List<DailyViewPoint> dailyViews;
  final List<TopPostViews> topPosts;
  final List<TopReferrer> topReferrers;
  final bool cloudflareEnabled;

  factory AnalyticsSummary.fromJson(Map<String, dynamic> json) {
    final dailyRaw = (json['daily_views'] as List<dynamic>? ?? const []);
    final postsRaw = (json['top_posts'] as List<dynamic>? ?? const []);
    final refsRaw = (json['top_referrers'] as List<dynamic>? ?? const []);
    return AnalyticsSummary(
      days: (json['days'] as num?)?.toInt() ?? 30,
      totalViews: (json['total_views'] as num?)?.toInt() ?? 0,
      viewsToday: (json['views_today'] as num?)?.toInt() ?? 0,
      viewsLast7Days: (json['views_last_7_days'] as num?)?.toInt() ?? 0,
      viewsPeriod: (json['views_period'] as num?)?.toInt() ?? 0,
      uniqueVisitorsPeriod:
          (json['unique_visitors_period'] as num?)?.toInt() ?? 0,
      dailyViews: dailyRaw
          .map((e) => DailyViewPoint.fromJson(e as Map<String, dynamic>))
          .toList(),
      topPosts: postsRaw
          .map((e) => TopPostViews.fromJson(e as Map<String, dynamic>))
          .toList(),
      topReferrers: refsRaw
          .map((e) => TopReferrer.fromJson(e as Map<String, dynamic>))
          .toList(),
      cloudflareEnabled: json['cloudflare_enabled'] as bool? ?? false,
    );
  }
}
