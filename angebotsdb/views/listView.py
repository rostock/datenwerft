from django.core.exceptions import PermissionDenied
from django.views.generic import TemplateView
from django_datatables_view.base_datatable_view import BaseDatatableView

from ..models.base import Provider
from ..models.services import Service
from ..utils import (
  get_object_actions,
  get_user_provider,
  is_administrative_user,
  is_angebotsdb_admin,
  is_responsible_reviewer,
)
from .functions import add_permission_context_elements


class DataTableView(BaseDatatableView):
  model = None


class ListView(TemplateView):
  """
  View for the Table page of AngebotsDB.
  """

  template_name = 'angebotsdb/list.html'
  model = None
  model_name = None
  model_lower = None
  model_verbose_name = None
  model_dict = None

  def dispatch(self, request, *args, **kwargs):
    """
    Check if user has permission to access the view.
    """
    if getattr(self.model, 'administrative_model', False) and not is_administrative_user(
      request.user
    ):
      raise PermissionDenied('Sie haben keine Berechtigung, diesen Eintrag zu verwalten.')
    return super().dispatch(request, *args, **kwargs)

  def __init__(self, *args, **kwargs):
    self.model = kwargs.pop('model', None)
    super().__init__(*args, **kwargs)
    if self.model:
      self.model_name = self.model.__name__
      self.model_lower = self.model_name.lower()
      self.model_verbose_name = getattr(self.model._meta, 'verbose_name', self.model_name)
      self.model_verbose_name_plural = getattr(
        self.model._meta, 'verbose_name_plural', self.model_name
      )
      self.model_dict = {
        field.name: {
          'verbose_name': getattr(field, 'verbose_name', field.name),
          'type': field.get_internal_type(),
        }
        for field in self.model._meta.get_fields()
        if getattr(field, 'concrete', False) and not getattr(field, 'many_to_many', False)
      }

  def get_context_data(self, **kwargs):
    """
    returns a dictionary containing the context data for the index page.
    """
    context = super().get_context_data(**kwargs)
    context = add_permission_context_elements(context, self.request.user)
    if self.model:
      is_service_model = not self.model._meta.abstract and issubclass(self.model, Service)
      is_admin = self.request.user.is_superuser or is_angebotsdb_admin(self.request.user)

      if is_service_model:
        provider = get_user_provider(self.request.user)
        if is_admin:
          # Admins sehen alle Services inklusive Draft-Copies
          queryset = self.model.objects.all()
        elif provider:
          # Provider sehen alle eigenen Services (Originale + Forks)
          queryset = self.model.objects.filter(host=provider)
        else:
          # Nutzer ohne Provider sehen nur Originale
          queryset = self.model.objects.filter(published_version__isnull=True)
      else:
        provider = None
        queryset = self.model.objects.all()

      # Hierarchische Liste für das Template aufbauen:
      # Bei Providern und Admins erscheinen Forks (Draft-Copies) direkt unter
      # ihrem Original mit Sub-Nummerierung (1.1, 2.1, ...) und Einrückung.
      show_forks = is_service_model and (is_admin or provider is not None)
      if show_forks:
        originals = queryset.filter(published_version__isnull=True)
        annotated_objects = []
        parent_num = 0
        for svc in originals:
          parent_num += 1
          copies = list(queryset.filter(published_version=svc))
          has_draft = len(copies) > 0
          annotated_objects.append(
            {
              'obj': svc,
              'display_number': str(parent_num),
              'is_fork': False,
              'tree_prefix': '',
              'has_draft_copy': has_draft,
            }
          )
          for j, copy in enumerate(copies):
            tree_char = '└─' if j == len(copies) - 1 else '├─'
            annotated_objects.append(
              {
                'obj': copy,
                'display_number': f'{parent_num}.{j + 1}',
                'is_fork': True,
                'tree_prefix': tree_char,
                'has_draft_copy': False,
              }
            )
      else:
        annotated_objects = [
          {
            'obj': obj,
            'display_number': str(i),
            'is_fork': False,
            'tree_prefix': '',
            'has_draft_copy': False,
          }
          for i, obj in enumerate(queryset, start=1)
        ]

      # Direktfreigabe einmal pro Request bestimmen, nicht pro Zeile.
      auto_publish = is_service_model and is_responsible_reviewer(
        self.request.user, self.model.__name__.lower()
      )

      for item in annotated_objects:
        item['actions'] = get_object_actions(
          self.request.user,
          item['obj'],
          self.model,
          has_draft_copy=item['has_draft_copy'],
          auto_publish=auto_publish,
        )

      context['model'] = self.model
      context['model_name'] = self.model_name or self.model.__name__
      context['model_lower'] = self.model_lower or self.model.__name__.lower()
      context['model_verbose_name'] = self.model_verbose_name or getattr(
        self.model._meta,
        'verbose_name',
        self.model.__name__,
      )
      context['model_verbose_name_plural'] = self.model_verbose_name_plural or getattr(
        self.model._meta,
        'verbose_name_plural',
        self.model.__name__,
      )
      context['model_dict'] = self.model_dict or {}
      context['object_list'] = queryset
      context['objects'] = queryset
      context['annotated_objects'] = annotated_objects

      if hasattr(self.model, 'list_fields'):
        context['list_fields'] = self.model.list_fields
      context['model_icon'] = getattr(self.model, 'icon', None)
      context['model_icon_plural'] = getattr(self.model, 'icon_plural', None)

      if getattr(self.model, 'administrative_model', False):
        context['user_can_create'] = is_admin
      else:
        context['user_can_create'] = is_admin or self.model != Provider

    return context
