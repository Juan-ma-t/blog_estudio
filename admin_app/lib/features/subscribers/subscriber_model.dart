class Subscriber {
  const Subscriber({
    required this.id,
    required this.email,
    required this.confirmed,
    required this.createdAt,
  });

  final int id;
  final String email;
  final bool confirmed;
  final DateTime createdAt;

  factory Subscriber.fromJson(Map<String, dynamic> json) {
    return Subscriber(
      id: (json['id'] as num).toInt(),
      email: json['email'] as String,
      confirmed: (json['confirmed'] as bool?) ?? false,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }
}

class SubscribersPage {
  const SubscribersPage({
    required this.items,
    required this.total,
  });

  final List<Subscriber> items;
  final int total;

  factory SubscribersPage.fromJson(Map<String, dynamic> json) {
    final rawItems = (json['items'] as List<dynamic>)
        .cast<Map<String, dynamic>>();
    return SubscribersPage(
      items: rawItems.map(Subscriber.fromJson).toList(),
      total: (json['total'] as num).toInt(),
    );
  }
}
