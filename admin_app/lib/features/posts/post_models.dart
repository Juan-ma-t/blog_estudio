class CategorySummary {
  const CategorySummary({
    required this.id,
    required this.name,
    required this.slug,
  });

  final int id;
  final String name;
  final String slug;

  factory CategorySummary.fromJson(Map<String, dynamic> json) {
    return CategorySummary(
      id: (json['id'] as num).toInt(),
      name: json['name'] as String,
      slug: json['slug'] as String,
    );
  }
}

class PostSource {
  const PostSource({
    required this.title,
    this.url,
    this.note,
  });

  final String title;
  final String? url;
  final String? note;

  factory PostSource.fromJson(Map<String, dynamic> json) {
    return PostSource(
      title: json['title'] as String,
      url: json['url'] as String?,
      note: json['note'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    String? clean(String? value) {
      if (value == null) return null;
      final trimmed = value.trim();
      return trimmed.isEmpty ? null : trimmed;
    }

    return {
      'title': title.trim(),
      'url': clean(url),
      'note': clean(note),
    };
  }
}

enum PostStatus {
  draft('draft', 'Borrador'),
  published('published', 'Publicado'),
  archived('archived', 'Archivado');

  const PostStatus(this.apiValue, this.label);

  final String apiValue;
  final String label;

  static PostStatus fromApi(String value) {
    return PostStatus.values.firstWhere(
      (s) => s.apiValue == value,
      orElse: () => PostStatus.draft,
    );
  }
}

class Post {
  const Post({
    required this.id,
    required this.title,
    required this.slug,
    required this.contentMd,
    required this.status,
    required this.readingTimeMin,
    required this.createdAt,
    required this.updatedAt,
    this.excerpt,
    this.coverImageUrl,
    this.coverImageAlt,
    this.metaTitle,
    this.metaDescription,
    this.sources = const [],
    this.publishedAt,
    this.categoryId,
    this.category,
  });

  final int id;
  final String title;
  final String slug;
  final String? excerpt;
  final String contentMd;
  final String? coverImageUrl;
  final String? coverImageAlt;
  final PostStatus status;
  final int readingTimeMin;
  final String? metaTitle;
  final String? metaDescription;
  final List<PostSource> sources;
  final DateTime? publishedAt;
  final int? categoryId;
  final CategorySummary? category;
  final DateTime createdAt;
  final DateTime updatedAt;

  bool get isPublished => status == PostStatus.published;

  factory Post.fromJson(Map<String, dynamic> json) {
    final rawSources = (json['sources'] as List<dynamic>?)
            ?.cast<Map<String, dynamic>>() ??
        const [];
    return Post(
      id: (json['id'] as num).toInt(),
      title: json['title'] as String,
      slug: json['slug'] as String,
      excerpt: json['excerpt'] as String?,
      contentMd: (json['content_md'] as String?) ?? '',
      coverImageUrl: json['cover_image_url'] as String?,
      coverImageAlt: json['cover_image_alt'] as String?,
      status: PostStatus.fromApi(json['status'] as String),
      readingTimeMin: (json['reading_time_min'] as num?)?.toInt() ?? 1,
      metaTitle: json['meta_title'] as String?,
      metaDescription: json['meta_description'] as String?,
      sources: rawSources.map(PostSource.fromJson).toList(),
      publishedAt: json['published_at'] != null
          ? DateTime.parse(json['published_at'] as String)
          : null,
      categoryId: (json['category_id'] as num?)?.toInt(),
      category: json['category'] != null
          ? CategorySummary.fromJson(json['category'] as Map<String, dynamic>)
          : null,
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
    );
  }
}

class PostsPage {
  const PostsPage({
    required this.items,
    required this.total,
  });

  final List<Post> items;
  final int total;

  factory PostsPage.fromJson(Map<String, dynamic> json) {
    final rawItems = (json['items'] as List<dynamic>)
        .cast<Map<String, dynamic>>();
    return PostsPage(
      items: rawItems.map(Post.fromJson).toList(),
      total: (json['total'] as num).toInt(),
    );
  }
}

class PostDraftPayload {
  const PostDraftPayload({
    required this.title,
    required this.contentMd,
    required this.status,
    this.slug,
    this.excerpt,
    this.coverImageUrl,
    this.coverImageAlt,
    this.metaTitle,
    this.metaDescription,
    this.sources = const [],
    this.categoryId,
  });

  final String title;
  final String? slug;
  final String? excerpt;
  final String contentMd;
  final String? coverImageUrl;
  final String? coverImageAlt;
  final PostStatus status;
  final String? metaTitle;
  final String? metaDescription;
  final List<PostSource> sources;
  final int? categoryId;

  Map<String, dynamic> toJson({bool includeEmptySlug = false}) {
    String? clean(String? value) {
      if (value == null) return null;
      final trimmed = value.trim();
      return trimmed.isEmpty ? null : trimmed;
    }

    final cleanSlug = clean(slug);
    return {
      'title': title.trim(),
      if (cleanSlug != null || includeEmptySlug) 'slug': cleanSlug,
      'excerpt': clean(excerpt),
      'content_md': contentMd,
      'cover_image_url': clean(coverImageUrl),
      'cover_image_alt': clean(coverImageAlt),
      'status': status.apiValue,
      'meta_title': clean(metaTitle),
      'meta_description': clean(metaDescription),
      'sources': sources.map((s) => s.toJson()).toList(),
      'category_id': categoryId,
    };
  }
}
