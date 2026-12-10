import '../../core/api_client.dart';
import 'analytics_models.dart';

class AnalyticsRepository {
  AnalyticsRepository({required this._apiClient});

  final ApiClient _apiClient;

  Future<AnalyticsSummary> fetchSummary({int days = 30}) async {
    final json = await _apiClient.getJson(
      '/api/analytics/summary',
      queryParameters: {'days': '$days'},
    ) as Map<String, dynamic>;
    return AnalyticsSummary.fromJson(json);
  }
}
