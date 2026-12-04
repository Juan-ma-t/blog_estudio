import '../../core/api_client.dart';
import 'subscriber_model.dart';

class SubscribersRepository {
  SubscribersRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<SubscribersPage> fetchSubscribers({int skip = 0, int limit = 100}) async {
    final json = await _apiClient.getJson(
      '/api/subscribers',
      queryParameters: {
        'skip': '$skip',
        'limit': '$limit',
      },
    ) as Map<String, dynamic>;
    return SubscribersPage.fromJson(json);
  }
}
