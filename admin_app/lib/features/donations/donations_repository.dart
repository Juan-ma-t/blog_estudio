import '../../core/api_client.dart';
import 'donation_settings_model.dart';

class DonationsRepository {
  DonationsRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<DonationSettings> fetchSettings() async {
    final json = await _apiClient.getJson('/api/donations/settings')
        as Map<String, dynamic>;
    return DonationSettings.fromJson(json);
  }

  Future<DonationSettings> updateSettings(DonationSettings settings) async {
    final json = await _apiClient.putJson(
      '/api/donations/settings',
      body: settings.toUpdateJson(),
    ) as Map<String, dynamic>;
    return DonationSettings.fromJson(json);
  }
}
