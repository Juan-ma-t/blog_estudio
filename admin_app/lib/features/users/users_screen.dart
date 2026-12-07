import 'package:flutter/material.dart';

import '../../core/api_client.dart';
import '../../core/widgets/state_views.dart';
import '../auth/auth_models.dart';
import 'users_view_model.dart';

class UsersScreen extends StatefulWidget {
  const UsersScreen({
    super.key,
    required this.viewModel,
    required this.currentUserId,
  });

  final UsersViewModel viewModel;
  final int? currentUserId;

  @override
  State<UsersScreen> createState() => _UsersScreenState();
}

class _UsersScreenState extends State<UsersScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      widget.viewModel.loadUsers();
    });
  }

  Future<void> _openUserDialog({AdminUser? existing}) async {
    final formKey = GlobalKey<FormState>();
    final nameController = TextEditingController(text: existing?.name ?? '');
    final emailController = TextEditingController(text: existing?.email ?? '');
    final passwordController = TextEditingController();

    String selectedRole = existing?.role ?? 'writer';
    bool isActive = existing?.isActive ?? true;
    bool saving = false;
    String? dialogError;
    final isSelf = existing != null && existing.id == widget.currentUserId;

    await showDialog<void>(
      context: context,
      builder: (dialogContext) {
        return StatefulBuilder(
          builder: (context, setDialogState) {
            return AlertDialog(
              title: Text(
                existing == null ? 'Nuevo escritor / usuario' : 'Editar usuario',
              ),
              content: SizedBox(
                width: 440,
                child: Form(
                  key: formKey,
                  child: SingleChildScrollView(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (dialogError != null) ...[
                          Text(
                            dialogError!,
                            style: TextStyle(
                              color: Theme.of(context).colorScheme.error,
                            ),
                          ),
                          const SizedBox(height: 12),
                        ],
                        TextFormField(
                          key: const Key('user_name_field'),
                          controller: nameController,
                          enabled: !saving,
                          decoration: const InputDecoration(
                            labelText: 'Nombre público *',
                            hintText: 'Ej. Juanma, Ana Pérez',
                          ),
                          validator: (val) {
                            if (val == null || val.trim().length < 2) {
                              return 'Ingresa al menos 2 caracteres.';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        if (existing == null) ...[
                          TextFormField(
                            key: const Key('user_email_field'),
                            controller: emailController,
                            enabled: !saving,
                            keyboardType: TextInputType.emailAddress,
                            decoration: const InputDecoration(
                              labelText: 'Correo electrónico *',
                              hintText: 'escritor@ejemplo.com',
                            ),
                            validator: (val) {
                              final text = (val ?? '').trim();
                              if (text.isEmpty || !text.contains('@')) {
                                return 'Ingresa un correo válido.';
                              }
                              return null;
                            },
                          ),
                          const SizedBox(height: 12),
                        ],
                        TextFormField(
                          key: const Key('user_password_field'),
                          controller: passwordController,
                          enabled: !saving,
                          obscureText: true,
                          decoration: InputDecoration(
                            labelText: existing == null
                                ? 'Contraseña (mín. 8 caracteres) *'
                                : 'Nueva contraseña (opcional)',
                          ),
                          validator: (val) {
                            final text = val ?? '';
                            if (existing == null && text.length < 8) {
                              return 'La contraseña debe tener al menos 8 caracteres.';
                            }
                            if (existing != null &&
                                text.isNotEmpty &&
                                text.length < 8) {
                              return 'Mínimo 8 caracteres si deseas cambiarla.';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 12),
                        DropdownButtonFormField<String>(
                          key: const Key('user_role_dropdown'),
                          initialValue: selectedRole,
                          decoration: const InputDecoration(
                            labelText: 'Rol',
                            helperText:
                                'Escritor: gestiona artículos, categorías e imágenes. Admin: acceso total.',
                          ),
                          items: const [
                            DropdownMenuItem(
                              value: 'writer',
                              child: Text('Escritor'),
                            ),
                            DropdownMenuItem(
                              value: 'admin',
                              child: Text('Administrador'),
                            ),
                          ],
                          onChanged: (saving || isSelf)
                              ? null
                              : (val) {
                                  if (val != null) {
                                    setDialogState(() => selectedRole = val);
                                  }
                                },
                        ),
                        if (existing != null) ...[
                          const SizedBox(height: 8),
                          SwitchListTile.adaptive(
                            contentPadding: EdgeInsets.zero,
                            title: const Text('Cuenta activa'),
                            subtitle: Text(
                              isSelf
                                  ? 'No puedes desactivar tu propia cuenta.'
                                  : 'Si se desactiva, no podrá iniciar sesión.',
                            ),
                            value: isActive,
                            onChanged: (saving || isSelf)
                                ? null
                                : (val) =>
                                    setDialogState(() => isActive = val),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ),
              actions: [
                TextButton(
                  onPressed:
                      saving ? null : () => Navigator.of(dialogContext).pop(),
                  child: const Text('Cancelar'),
                ),
                FilledButton(
                  key: const Key('user_save_button'),
                  onPressed: saving
                      ? null
                      : () async {
                          if (!(formKey.currentState?.validate() ?? false)) {
                            return;
                          }
                          setDialogState(() {
                            saving = true;
                            dialogError = null;
                          });
                          try {
                            if (existing == null) {
                              await widget.viewModel.createUser(
                                name: nameController.text,
                                email: emailController.text,
                                password: passwordController.text,
                                role: selectedRole,
                              );
                            } else {
                              await widget.viewModel.updateUser(
                                id: existing.id,
                                name: nameController.text,
                                role: isSelf ? null : selectedRole,
                                isActive: isSelf ? null : isActive,
                                password: passwordController.text.isNotEmpty
                                    ? passwordController.text
                                    : null,
                              );
                            }
                            if (dialogContext.mounted) {
                              Navigator.of(dialogContext).pop();
                            }
                          } on ApiException catch (e) {
                            setDialogState(() {
                              dialogError = e.message;
                              saving = false;
                            });
                          }
                        },
                  child: saving
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Text('Guardar'),
                ),
              ],
            );
          },
        );
      },
    );

    nameController.dispose();
    emailController.dispose();
    passwordController.dispose();
  }

  Future<void> _confirmDelete(AdminUser user) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Eliminar usuario'),
        content: Text(
          '¿Eliminar a "${user.name}" (${user.email})? '
          'Sus artículos publicados se conservarán en el blog.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(ctx).colorScheme.error,
            ),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Eliminar'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;

    try {
      await widget.viewModel.deleteUser(user.id);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Usuario "${user.name}" eliminado.')),
        );
      }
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
          if (vm.isLoading && vm.users.isEmpty) {
            return const LoadingView(message: 'Cargando usuarios...');
          }
          if (vm.errorMessage != null && vm.users.isEmpty) {
            return ErrorView(
              message: vm.errorMessage!,
              onRetry: vm.loadUsers,
            );
          }

          return RefreshIndicator(
            onRefresh: vm.loadUsers,
            child: ListView.separated(
              padding: const EdgeInsets.fromLTRB(20, 16, 20, 90),
              itemCount: vm.users.length,
              separatorBuilder: (_, _) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final user = vm.users[index];
                final isSelf = user.id == widget.currentUserId;
                return Card(
                  child: ListTile(
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 8,
                    ),
                    leading: CircleAvatar(
                      backgroundColor: user.isAdmin
                          ? theme.colorScheme.primaryContainer
                          : theme.colorScheme.secondaryContainer,
                      child: Icon(
                        user.isAdmin ? Icons.shield_outlined : Icons.edit_outlined,
                        color: user.isAdmin
                            ? theme.colorScheme.onPrimaryContainer
                            : theme.colorScheme.onSecondaryContainer,
                      ),
                    ),
                    title: Wrap(
                      spacing: 8,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: [
                        Text(
                          user.name,
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        Chip(
                          label: Text(
                            user.roleLabel,
                            style: const TextStyle(fontSize: 12),
                          ),
                          visualDensity: VisualDensity.compact,
                        ),
                        if (!user.isActive)
                          Chip(
                            label: const Text(
                              'Inactivo',
                              style: TextStyle(fontSize: 12),
                            ),
                            backgroundColor: theme.colorScheme.errorContainer,
                            visualDensity: VisualDensity.compact,
                          ),
                        if (isSelf)
                          Text(
                            '(Tú)',
                            style: theme.textTheme.bodySmall?.copyWith(
                              color: theme.colorScheme.primary,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                      ],
                    ),
                    subtitle: Text(user.email),
                    trailing: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        IconButton(
                          tooltip: 'Editar usuario',
                          onPressed: () => _openUserDialog(existing: user),
                          icon: const Icon(Icons.edit_outlined),
                        ),
                        if (!isSelf)
                          IconButton(
                            tooltip: 'Eliminar usuario',
                            onPressed: () => _confirmDelete(user),
                            icon: Icon(
                              Icons.delete_outline,
                              color: theme.colorScheme.error,
                            ),
                          ),
                      ],
                    ),
                  ),
                );
              },
            ),
          );
        },
      ),
      floatingActionButton: FloatingActionButton.extended(
        key: const Key('new_user_fab'),
        heroTag: 'users_fab',
        onPressed: () => _openUserDialog(),
        icon: const Icon(Icons.person_add_alt_1_outlined),
        label: const Text('Nuevo escritor'),
      ),
    );
  }
}
