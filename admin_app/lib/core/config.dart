/// Configuración global del panel de administración.
///
/// En producción se puede sobrescribir al compilar:
/// `flutter build web --dart-define=API_BASE_URL=https://tu-dominio.com`
class AppConfig {
  const AppConfig._();

  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );
}
