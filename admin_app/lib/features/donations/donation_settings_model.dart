class DonationSettings {
  const DonationSettings({
    required this.enabled,
    this.kofiUrl,
    this.buyMeACoffeeUrl,
    this.description,
    this.updatedAt,
  });

  final bool enabled;
  final String? kofiUrl;
  final String? buyMeACoffeeUrl;
  final String? description;
  final DateTime? updatedAt;

  factory DonationSettings.fromJson(Map<String, dynamic> json) {
    return DonationSettings(
      enabled: (json['enabled'] as bool?) ?? false,
      kofiUrl: json['kofi_url'] as String?,
      buyMeACoffeeUrl: json['buymeacoffee_url'] as String?,
      description: json['description'] as String?,
      updatedAt: json['updated_at'] != null
          ? DateTime.parse(json['updated_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toUpdateJson() {
    String? clean(String? value) {
      if (value == null) return null;
      final trimmed = value.trim();
      return trimmed.isEmpty ? null : trimmed;
    }

    return {
      'enabled': enabled,
      'kofi_url': clean(kofiUrl),
      'buymeacoffee_url': clean(buyMeACoffeeUrl),
      'description': clean(description),
    };
  }
}
