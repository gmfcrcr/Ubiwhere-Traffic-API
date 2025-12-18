from rest_framework import permissions

class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Permissão customizada para permitir apenas leitura a utilizadores anónimos
    e CRUD completo a administradores.
    """

    def has_permission(self, request, view):
        # Métodos de leitura são permitidos a todos
        if request.method in permissions.SAFE_METHODS:
            return True

        # Métodos de escrita apenas para staff/admin
        return request.user and request.user.is_staff

    def has_object_permission(self, request, view, obj):
        # Leitura permitida a todos
        if request.method in permissions.SAFE_METHODS:
            return True

        # Escrita apenas para staff/admin
        return request.user and request.user.is_staff

class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Permissão para permitir apenas aos donos dos objetos editá-los.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.user == request.user