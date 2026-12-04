import 'package:flutter/material.dart';

import '../../core/widgets/state_views.dart';
import 'subscribers_view_model.dart';

class SubscribersScreen extends StatefulWidget {
  const SubscribersScreen({
    super.key,
    required this.viewModel,
  });

  final SubscribersViewModel viewModel;

  @override
  State<SubscribersScreen> createState() => _SubscribersScreenState();
}

class _SubscribersScreenState extends State<SubscribersScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.viewModel.loadSubscribers();
    });
  }

  String _formatDate(DateTime dt) {
    final local = dt.toLocal();
    final day = local.day.toString().padLeft(2, '0');
    final month = local.month.toString().padLeft(2, '0');
    return '$day/$month/${local.year}';
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: ListenableBuilder(
        listenable: widget.viewModel,
        builder: (context, _) {
          final vm = widget.viewModel;
          if (vm.isLoading && vm.items.isEmpty) {
            return const LoadingView(message: 'Cargando suscriptores...');
          }
          if (vm.errorMessage != null && vm.items.isEmpty) {
            return ErrorView(
              message: vm.errorMessage!,
              onRetry: vm.loadSubscribers,
            );
          }
          if (vm.items.isEmpty) {
            return EmptyView(
              icon: Icons.mark_email_unread_outlined,
              title: 'Aún no hay suscriptores',
              subtitle:
                  'Los correos que se registren desde el inicio o al final de los artículos aparecerán aquí (solo lectura).',
              action: OutlinedButton.icon(
                onPressed: vm.loadSubscribers,
                icon: const Icon(Icons.refresh),
                label: const Text('Actualizar'),
              ),
            );
          }

          return Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(20, 16, 20, 8),
                child: Row(
                  children: [
                    Text(
                      '${vm.total} ${vm.total == 1 ? 'suscriptor registrado' : 'suscriptores registrados'}',
                      style: theme.textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    const Spacer(),
                    IconButton(
                      tooltip: 'Actualizar lista',
                      onPressed: vm.loadSubscribers,
                      icon: const Icon(Icons.refresh),
                    ),
                  ],
                ),
              ),
              if (vm.isLoading) const LinearProgressIndicator(),
              Expanded(
                child: RefreshIndicator(
                  onRefresh: vm.loadSubscribers,
                  child: ListView.separated(
                    padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
                    itemCount: vm.items.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 8),
                    itemBuilder: (context, index) {
                      final sub = vm.items[index];
                      return Card(
                        child: ListTile(
                          leading: CircleAvatar(
                            backgroundColor:
                                theme.colorScheme.primaryContainer,
                            child: Icon(
                              Icons.mail_outline,
                              color: theme.colorScheme.onPrimaryContainer,
                            ),
                          ),
                          title: Text(
                            sub.email,
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                          subtitle: Text(
                            'Registrado el ${_formatDate(sub.createdAt)}',
                          ),
                          trailing: Chip(
                            label: Text(
                              sub.confirmed ? 'Confirmado' : 'Pendiente',
                              style: const TextStyle(fontSize: 12),
                            ),
                            visualDensity: VisualDensity.compact,
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
