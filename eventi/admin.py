from django.contrib import admin
from .models import Event, User


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "start", "author", "status"]
    list_filter = ["status", "category"]
    readonly_fields = ["author", "players", "invited"]

    def save_model(self, request, obj, form, change):
        if not change and not obj.author_id:
            obj.author = request.user
            obj.proposer_name = request.user.get_full_name() or request.user.email
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        if obj and (obj.ledger or obj.settled):
            return [*self.readonly_fields, "buy_in", "euros", "variant", "cashout", "category"]
        return self.readonly_fields
    actions = ["approve", "reject"]

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    has_add_permission = has_change_permission
    has_delete_permission = has_change_permission
    has_view_permission = has_change_permission

    @admin.action(description="Approve selected proposals")
    def approve(self, request, queryset):
        queryset.filter(status=Event.Status.PENDING).update(status=Event.Status.APPROVED)

    @admin.action(description="Reject selected proposals")
    def reject(self, request, queryset):
        queryset.filter(status=Event.Status.PENDING).update(status=Event.Status.REJECTED)
@admin.register(User)
class AccountAdmin(admin.ModelAdmin):
    list_display = ["email", "first_name", "last_name", "is_active", "is_superuser"]
    search_fields = ["email", "first_name", "last_name"]
    fields = list_display
    readonly_fields = list_display
    actions = None

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser and (obj is None or obj.pk != request.user.pk)
