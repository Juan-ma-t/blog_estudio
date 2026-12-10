import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../core/widgets/state_views.dart';
import 'analytics_models.dart';
import 'analytics_view_model.dart';

/// Panel de estadísticas propias del blog (visitas humanas, top artículos y fuentes).
class AnalyticsScreen extends StatefulWidget {
  const AnalyticsScreen({
    super.key,
    required this.viewModel,
  });

  final AnalyticsViewModel viewModel;

  @override
  State<AnalyticsScreen> createState() => _AnalyticsScreenState();
}

class _AnalyticsScreenState extends State<AnalyticsScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        widget.viewModel.loadSummary();
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: widget.viewModel,
      builder: (context, _) {
        final vm = widget.viewModel;
        final summary = vm.summary;

        if (vm.isLoading && summary == null) {
          return const LoadingView(message: 'Cargando estadísticas...');
        }

        if (vm.errorMessage != null && summary == null) {
          return ErrorView(
            message: vm.errorMessage!,
            onRetry: () => vm.loadSummary(),
          );
        }

        if (summary == null) {
          return const LoadingView(message: 'Cargando estadísticas...');
        }

        return RefreshIndicator(
          onRefresh: () => vm.loadSummary(),
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              _buildHeader(context, vm),
              const SizedBox(height: 16),
              if (vm.errorMessage != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: MaterialBanner(
                    content: Text(vm.errorMessage!),
                    actions: [
                      TextButton(
                        onPressed: () => vm.loadSummary(),
                        child: const Text('Reintentar'),
                      ),
                    ],
                  ),
                ),
              _buildKpiGrid(context, summary),
              const SizedBox(height: 16),
              _buildDailyChartCard(context, summary),
              const SizedBox(height: 16),
              LayoutBuilder(
                builder: (context, constraints) {
                  final wide = constraints.maxWidth >= 780;
                  final topPostsCard = _buildTopPostsCard(context, summary);
                  final referrersCard = _buildReferrersCard(context, summary);
                  if (wide) {
                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(flex: 3, child: topPostsCard),
                        const SizedBox(width: 16),
                        Expanded(flex: 2, child: referrersCard),
                      ],
                    );
                  }
                  return Column(
                    children: [
                      topPostsCard,
                      const SizedBox(height: 16),
                      referrersCard,
                    ],
                  );
                },
              ),
              const SizedBox(height: 16),
              _buildCloudflareCard(context, summary.cloudflareEnabled),
            ],
          ),
        );
      },
    );
  }

  Widget _buildHeader(BuildContext context, AnalyticsViewModel vm) {
    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: 12,
      runSpacing: 12,
      children: [
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Visitas del blog',
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 2),
            Text(
              'Lectores reales (bots filtrados, sin cookies ni datos personales).',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: Theme.of(context).colorScheme.onSurfaceVariant,
                  ),
            ),
          ],
        ),
        Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            SegmentedButton<int>(
              segments: const [
                ButtonSegment(value: 7, label: Text('7 d')),
                ButtonSegment(value: 30, label: Text('30 d')),
                ButtonSegment(value: 90, label: Text('90 d')),
              ],
              selected: {vm.selectedDays},
              onSelectionChanged: (values) {
                if (values.isNotEmpty) {
                  vm.loadSummary(days: values.first);
                }
              },
            ),
            const SizedBox(width: 8),
            IconButton(
              tooltip: 'Actualizar',
              onPressed: vm.isLoading ? null : () => vm.loadSummary(),
              icon: vm.isLoading
                  ? const SizedBox(
                      width: 18,
                      height: 18,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.refresh_rounded),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildKpiGrid(BuildContext context, AnalyticsSummary summary) {
    final cards = [
      _KpiData(
        label: 'Visitas totales',
        value: '${summary.totalViews}',
        icon: Icons.visibility_outlined,
        subtitle: 'Histórico completo',
      ),
      _KpiData(
        label: 'Hoy',
        value: '${summary.viewsToday}',
        icon: Icons.today_outlined,
        subtitle: 'Día actual (UTC)',
      ),
      _KpiData(
        label: 'Últimos 7 días',
        value: '${summary.viewsLast7Days}',
        icon: Icons.trending_up_rounded,
        subtitle: 'Vistas acumuladas',
      ),
      _KpiData(
        label: 'Visitantes únicos',
        value: '${summary.uniqueVisitorsPeriod}',
        icon: Icons.people_outline_rounded,
        subtitle: 'En ${summary.days} días (${summary.viewsPeriod} vistas)',
      ),
    ];

    return LayoutBuilder(
      builder: (context, constraints) {
        final columns = constraints.maxWidth >= 900
            ? 4
            : (constraints.maxWidth >= 520 ? 2 : 1);
        const spacing = 12.0;
        final cardWidth =
            (constraints.maxWidth - spacing * (columns - 1)) / columns;

        return Wrap(
          spacing: spacing,
          runSpacing: spacing,
          children: [
            for (final item in cards)
              SizedBox(
                width: cardWidth,
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Icon(
                              item.icon,
                              size: 18,
                              color: Theme.of(context).colorScheme.primary,
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                item.label,
                                style: Theme.of(context)
                                    .textTheme
                                    .labelLarge
                                    ?.copyWith(
                                      color: Theme.of(context)
                                          .colorScheme
                                          .onSurfaceVariant,
                                    ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        Text(
                          item.value,
                          style: Theme.of(context)
                              .textTheme
                              .headlineMedium
                              ?.copyWith(fontWeight: FontWeight.w700),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          item.subtitle,
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                color: Theme.of(context)
                                    .colorScheme
                                    .onSurfaceVariant,
                              ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        );
      },
    );
  }

  Widget _buildDailyChartCard(BuildContext context, AnalyticsSummary summary) {
    final points = summary.dailyViews;
    final maxViews = points.fold<int>(
      1,
      (prev, item) => math.max(prev, item.views),
    );
    final primary = Theme.of(context).colorScheme.primary;
    final surfaceVariant =
        Theme.of(context).colorScheme.surfaceContainerHighest;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Visitas por día (últimos ${summary.days} días)',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 16),
            if (points.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 24),
                child: Center(child: Text('Sin datos en este periodo.')),
              )
            else ...[
              SizedBox(
                height: 150,
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    for (final point in points)
                      Expanded(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 1.5),
                          child: Tooltip(
                            message:
                                '${point.date}\n${point.views} visitas · ${point.uniqueVisitors} únicos',
                            child: Align(
                              alignment: Alignment.bottomCenter,
                              child: FractionallySizedBox(
                                heightFactor: point.views == 0
                                    ? 0.04
                                    : (point.views / maxViews).clamp(0.08, 1.0),
                                child: DecoratedBox(
                                  decoration: BoxDecoration(
                                    color: point.views == 0
                                        ? surfaceVariant
                                        : primary,
                                    borderRadius: const BorderRadius.vertical(
                                      top: Radius.circular(4),
                                    ),
                                  ),
                                  child: const SizedBox.expand(),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    points.first.date,
                    style: Theme.of(context).textTheme.labelSmall,
                  ),
                  if (points.length > 2)
                    Text(
                      points[points.length ~/ 2].date,
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                  Text(
                    points.last.date,
                    style: Theme.of(context).textTheme.labelSmall,
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildTopPostsCard(BuildContext context, AnalyticsSummary summary) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Artículos más leídos (${summary.days} días)',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 12),
            if (summary.topPosts.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 12),
                child: Text(
                  'Todavía no hay visitas registradas a artículos en este periodo.',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        color: Theme.of(context).colorScheme.onSurfaceVariant,
                      ),
                ),
              )
            else
              for (var i = 0; i < summary.topPosts.length; i++) ...[
                if (i > 0) const Divider(height: 1),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: CircleAvatar(
                    radius: 14,
                    child: Text(
                      '${i + 1}',
                      style: const TextStyle(fontSize: 12),
                    ),
                  ),
                  title: Text(
                    summary.topPosts[i].title,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                  ),
                  subtitle: Text('/blog/${summary.topPosts[i].slug}'),
                  trailing: Chip(
                    label: Text('${summary.topPosts[i].views}'),
                  ),
                ),
              ],
          ],
        ),
      ),
    );
  }

  Widget _buildReferrersCard(BuildContext context, AnalyticsSummary summary) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'De dónde llegan (${summary.days} días)',
              style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
            ),
            const SizedBox(height: 12),
            if (summary.topReferrers.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 12),
                child: Text(
                  'Las visitas registradas fueron acceso directo o sin referente externo.',
                  style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        color: Theme.of(context).colorScheme.onSurfaceVariant,
                      ),
                ),
              )
            else
              for (var i = 0; i < summary.topReferrers.length; i++) ...[
                if (i > 0) const Divider(height: 1),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.public_rounded, size: 20),
                  title: Text(summary.topReferrers[i].host),
                  trailing: Text(
                    '${summary.topReferrers[i].views}',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                ),
              ],
          ],
        ),
      ),
    );
  }

  Widget _buildCloudflareCard(BuildContext context, bool enabled) {
    final colorScheme = Theme.of(context).colorScheme;
    return Card(
      color: enabled
          ? colorScheme.primaryContainer.withValues(alpha: 0.45)
          : colorScheme.surfaceContainerLow,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(
              enabled ? Icons.cloud_done_outlined : Icons.cloud_queue_outlined,
              color: enabled ? colorScheme.primary : colorScheme.onSurfaceVariant,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    enabled
                        ? 'Cloudflare Web Analytics: Activo'
                        : 'Cloudflare Web Analytics: Pendiente de token',
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    enabled
                        ? 'El blog está enviando métricas sin cookies a tu panel de Cloudflare (países, navegadores y Core Web Vitals).'
                        : 'Crea tu sitio en Cloudflare → Analytics & Logs → Web Analytics y pega el token en CLOUDFLARE_WEB_ANALYTICS_TOKEN en Render.',
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _KpiData {
  const _KpiData({
    required this.label,
    required this.value,
    required this.icon,
    required this.subtitle,
  });

  final String label;
  final String value;
  final IconData icon;
  final String subtitle;
}
