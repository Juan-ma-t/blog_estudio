import 'package:flutter/material.dart';

import '../../core/api_client.dart';
import '../../core/widgets/state_views.dart';
import 'donation_settings_model.dart';
import 'donations_view_model.dart';

class DonationsSettingsScreen extends StatefulWidget {
  const DonationsSettingsScreen({
    super.key,
    required this.viewModel,
  });

  final DonationsViewModel viewModel;

  @override
  State<DonationsSettingsScreen> createState() =>
      _DonationsSettingsScreenState();
}

class _DonationsSettingsScreenState extends State<DonationsSettingsScreen> {
  final _formKey = GlobalKey<FormState>();
  final _kofiController = TextEditingController();
  final _bmacController = TextEditingController();
  final _descriptionController = TextEditingController();

  bool _enabled = false;
  bool _hydrated = false;

  @override
  void initState() {
    super.initState();
    widget.viewModel.addListener(_syncFromViewModel);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.viewModel.loadSettings();
    });
  }

  void _syncFromViewModel() {
    final loaded = widget.viewModel.settings;
    if (loaded != null && !_hydrated) {
      setState(() {
        _enabled = loaded.enabled;
        _kofiController.text = loaded.kofiUrl ?? '';
        _bmacController.text = loaded.buyMeACoffeeUrl ?? '';
        _descriptionController.text = loaded.description ?? '';
        _hydrated = true;
      });
    }
  }

  @override
  void dispose() {
    widget.viewModel.removeListener(_syncFromViewModel);
    _kofiController.dispose();
    _bmacController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  String? _validateOptionalUrl(String? value) {
    final trimmed = (value ?? '').trim();
    if (trimmed.isEmpty) return null;
    if (!trimmed.startsWith('https://') && !trimmed.startsWith('http://')) {
      return 'La URL debe comenzar con https:// o http://';
    }
    return null;
  }

  Future<void> _save() async {
    if (!(_formKey.currentState?.validate() ?? false)) return;

    try {
      final saved = await widget.viewModel.saveSettings(
        DonationSettings(
          enabled: _enabled,
          kofiUrl: _kofiController.text,
          buyMeACoffeeUrl: _bmacController.text,
          description: _descriptionController.text,
        ),
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            saved.enabled
                ? 'Donaciones activadas y visibles en el blog.'
                : 'Configuración guardada: banner y página de donaciones ocultos.',
          ),
        ),
      );
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.message)),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: ListenableBuilder(
        listenable: widget.viewModel,
        builder: (context, _) {
          final vm = widget.viewModel;
          if (vm.isLoading && vm.settings == null) {
            return const LoadingView(
              message: 'Cargando configuración de donaciones...',
            );
          }
          if (vm.errorMessage != null && vm.settings == null) {
            return ErrorView(
              message: vm.errorMessage!,
              onRetry: vm.loadSettings,
            );
          }

          return SingleChildScrollView(
            padding: const EdgeInsets.all(20),
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 640),
                child: Form(
                  key: _formKey,
                  child: Card(
                    child: Padding(
                      padding: const EdgeInsets.all(22),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Text(
                            'Configuración de Donaciones',
                            style: theme.textTheme.titleLarge?.copyWith(
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            'Activa o desactiva la visibilidad pública del botón de apoyo, '
                            'el enlace en la navegación, la página /donar y su entrada en el sitemap.',
                            style: theme.textTheme.bodyMedium?.copyWith(
                              color: theme.colorScheme.onSurfaceVariant,
                            ),
                          ),
                          const SizedBox(height: 16),
                          SwitchListTile.adaptive(
                            key: const Key('donations_enabled_switch'),
                            contentPadding: EdgeInsets.zero,
                            title: const Text(
                              'Mostrar banner y página de donaciones',
                              style: TextStyle(fontWeight: FontWeight.w600),
                            ),
                            subtitle: Text(
                              _enabled
                                  ? 'Visible en el blog público y en /donar.'
                                  : 'Oculto en todo el blog público (ideal mientras configuras tus cuentas).',
                            ),
                            value: _enabled,
                            onChanged: vm.isSaving
                                ? null
                                : (val) => setState(() => _enabled = val),
                          ),
                          const Divider(height: 28),
                          TextFormField(
                            key: const Key('donations_kofi_field'),
                            controller: _kofiController,
                            enabled: !vm.isSaving,
                            keyboardType: TextInputType.url,
                            decoration: const InputDecoration(
                              labelText: 'Enlace de Ko-fi (opcional)',
                              hintText: 'https://ko-fi.com/tu-usuario',
                              prefixIcon: Icon(Icons.coffee_outlined),
                            ),
                            validator: _validateOptionalUrl,
                          ),
                          const SizedBox(height: 14),
                          TextFormField(
                            key: const Key('donations_bmac_field'),
                            controller: _bmacController,
                            enabled: !vm.isSaving,
                            keyboardType: TextInputType.url,
                            decoration: const InputDecoration(
                              labelText: 'Enlace de Buy Me a Coffee (opcional)',
                              hintText: 'https://buymeacoffee.com/tu-usuario',
                              prefixIcon: Icon(Icons.local_cafe_outlined),
                            ),
                            validator: _validateOptionalUrl,
                          ),
                          const SizedBox(height: 14),
                          TextFormField(
                            key: const Key('donations_desc_field'),
                            controller: _descriptionController,
                            enabled: !vm.isSaving,
                            maxLines: 3,
                            decoration: const InputDecoration(
                              labelText:
                                  'Mensaje personalizado en /donar (opcional)',
                              hintText:
                                  'Explica en qué se invierten los aportes (hosting, dominio, nuevos apuntes)...',
                              alignLabelWithHint: true,
                            ),
                          ),
                          const SizedBox(height: 22),
                          Align(
                            alignment: Alignment.centerRight,
                            child: FilledButton.icon(
                              key: const Key('donations_save_button'),
                              onPressed: vm.isSaving ? null : _save,
                              icon: vm.isSaving
                                  ? const SizedBox(
                                      width: 16,
                                      height: 16,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                        color: Colors.white,
                                      ),
                                    )
                                  : const Icon(Icons.save_outlined),
                              label: const Text('Guardar configuración'),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}
