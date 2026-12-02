class MediaItem {
  const MediaItem({
    required this.id,
    required this.url,
    required this.width,
    required this.height,
    required this.markdown,
    required this.createdAt,
    this.altText,
  });

  final int id;
  final String url;
  final String? altText;
  final int width;
  final int height;
  final String markdown;
  final DateTime createdAt;

  factory MediaItem.fromJson(Map<String, dynamic> json) {
    final url = json['url'] as String;
    final alt = json['alt_text'] as String?;
    return MediaItem(
      id: (json['id'] as num).toInt(),
      url: url,
      altText: alt,
      width: (json['width'] as num).toInt(),
      height: (json['height'] as num).toInt(),
      markdown: (json['markdown'] as String?) ?? '![${alt ?? ''}]($url)',
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }
}

class MediaPage {
  const MediaPage({
    required this.items,
    required this.total,
  });

  final List<MediaItem> items;
  final int total;

  factory MediaPage.fromJson(Map<String, dynamic> json) {
    final rawItems = (json['items'] as List<dynamic>)
        .cast<Map<String, dynamic>>();
    return MediaPage(
      items: rawItems.map(MediaItem.fromJson).toList(),
      total: (json['total'] as num).toInt(),
    );
  }
}
