from django.contrib import admin
from django.db import transaction
from .notifications import notify_proposal, notify_proposal_decision
from .models import Event, User


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "start", "author", "status"]
    list_filter = ["status", "category"]
    readonly_fields = ["author", "players", "invited"]

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = Event.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
        if not change and not obj.author_id:
            obj.author = request.user
            obj.proposer_name = request.user.get_full_name() or request.user.email
        super().save_model(request, obj, form, change)
        if not change:
            transaction.on_commit(lambda: notify_proposal(obj))
        elif previous_status != obj.status:
            transaction.on_commit(lambda: notify_proposal_decision(obj, obj.status))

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
        self._review(queryset, Event.Status.APPROVED)

    @admin.action(description="Reject selected proposals")
    def reject(self, request, queryset):
        self._review(queryset, Event.Status.REJECTED)

    @staticmethod
    def _review(queryset, status):
        for event in queryset.filter(status=Event.Status.PENDING):
            changed = Event.objects.filter(pk=event.pk, status=Event.Status.PENDING).update(status=status)
            if changed:
                event.status = status
                notify_proposal_decision(event, status)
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
