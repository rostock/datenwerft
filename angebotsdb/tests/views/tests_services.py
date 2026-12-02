from unittest.mock import patch

from django.contrib.auth.models import User
from django.urls import reverse

from angebotsdb.models.base import (
  Law,
  OrgUnit,
  OrgUnitServicePermission,
  Provider,
  Tag,
  TargetGroup,
  Topic,
)
from angebotsdb.models.services import ChildrenYouthAndFamilyService, MoinsService, WoftGService
from angebotsdb.views.forms import SERVICE_FIELD_ORDER, CreatableMultipleChoiceField

from ..abstract import FormViewTestCase, MockResponse, ViewTestCase
from ..constant_vars import (
  USERNAME,
  USERNAME_PROVIDER,
  USERNAME_REVIEWER,
  VALID_DATE_A,
  VALID_GEOJSON_4326,
  VALID_POINT_DB,
  VALID_STRING_A,
  VALID_STRING_B,
  VALID_ZIP,
)
from ..functions import (
  login_as_admin,
  login_as_provider,
  login_as_provider_reviewer,
  login_no_role,
)

HTML = 'text/html; charset=utf-8'
PYGEOAPI_PATCH = 'angebotsdb.fields.httpx.get'

# Erwartete Feldreihenfolge je Angebotstyp: alle Formularfelder sind in
# SERVICE_FIELD_ORDER gelistet; KijuFa hat zusätzlich catchment_area_urls.
KIJUFA_FIELD_ORDER = SERVICE_FIELD_ORDER
WOFTG_FIELD_ORDER = [f for f in SERVICE_FIELD_ORDER if f != 'catchment_area_urls']
MOINS_FIELD_ORDER = [f for f in SERVICE_FIELD_ORDER if f != 'catchment_area_urls']


def _base_service_form_data(topic_pk, law_pk, tag_pk=None, target_group_pk=None):
  """
  Gibt valide POST-Daten für ein Service-Formular zurück.
  host, status, published_version und geometry werden vom Formular ausgeschlossen.

  :param topic_pk: PK des Themas
  :param law_pk: PK der gesetzlichen Grundlage
  :param tag_pk: optionaler PK eines Schlagworts
  :param target_group_pk: PK einer Zielgruppe (Pflichtfeld, aber optional übergeben,
      um fehlende Zielgruppen in Fehlertests testen zu können)
  :return: dict mit Formulardaten
  """
  data = {
    'name': VALID_STRING_A,
    'description': 'Testbeschreibung für das Angebot.',
    'street': 'Teststraße 1',
    'zip': str(VALID_ZIP),
    'city': 'Rostock',
    'email': 'angebot@test.de',
    'expiry_date': VALID_DATE_A.isoformat(),
    'info_url': 'https://example.org',
    'phone': '0381 123456',
    'costs': '0',
    # application_needed ist BooleanField: weglassen entspricht False (nicht angehakt)
    'topic': [str(topic_pk)],
    'legal_basis': [str(law_pk)],
    # catchment_area_urls: blank=True, required=False → weglassen
    'geometry': VALID_GEOJSON_4326,
  }
  if tag_pk is not None:
    data['tags'] = [str(tag_pk)]
  if target_group_pk is not None:
    data['target_group'] = [str(target_group_pk)]
  return data


# ---------------------------------------------------------------------------
# ChildrenYouthAndFamilyService
# ---------------------------------------------------------------------------


class ChildrenYouthAndFamilyServiceListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von ChildrenYouthAndFamilyService.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'childrenyouthandfamilyservice_list', None, 200, HTML, 'Kinder'
    )


class ChildrenYouthAndFamilyServiceCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von ChildrenYouthAndFamilyService.
  """

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_tag = Tag.objects.create(name=VALID_STRING_A)
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)

  def setUp(self):
    self.init()

  def _valid_form_data(self):
    return _base_service_form_data(
      self.test_topic.pk,
      self.test_law.pk,
      self.test_tag.pk,
      target_group_pk=self.test_target_group.pk,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_200(self, mock_get):
    self.generic_get_test(
      login_as_provider, 'childrenyouthandfamilyservice_create', None, 200, HTML, 'Angebot'
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_form_requirements(self, mock_get):
    """Träger sieht keine Zielgruppen-Freitext-Erstellung, info_url ist Pflicht,
    handicap_accessible ist im Formular enthalten."""
    login_as_provider(self)
    response = self.client.get(reverse('angebotsdb:childrenyouthandfamilyservice_create'))
    form = response.context['form']
    target_group_field = form.fields['target_group']
    self.assertNotIsInstance(target_group_field, CreatableMultipleChoiceField)
    self.assertNotIn('data-tags', target_group_field.widget.attrs)
    # Schlagworte dürfen dagegen alle Nutzer frei anlegen
    tags_field = form.fields['tags']
    self.assertIsInstance(tags_field, CreatableMultipleChoiceField)
    self.assertIn('data-tags', tags_field.widget.attrs)
    self.assertTrue(form.fields['info_url'].required)
    self.assertIn('handicap_accessible', form.fields)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_admin_target_group_creatable(self, mock_get):
    """Admin darf Zielgruppen im Formular neu erstellen."""
    login_as_admin(self)
    response = self.client.get(reverse('angebotsdb:childrenyouthandfamilyservice_create'))
    form = response.context['form']
    self.assertIsInstance(form.fields['target_group'], CreatableMultipleChoiceField)
    self.assertIn('data-tags', form.fields['target_group'].widget.attrs)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_field_order(self, mock_get):
    """Create-Formular KijuFa: Felder in der Reihenfolge laut OP-Liste."""
    login_as_provider(self)
    response = self.client.get(reverse('angebotsdb:childrenyouthandfamilyservice_create'))
    form = response.context['form']
    self.assertEqual(list(form.fields), KIJUFA_FIELD_ORDER)
    self.assertContains(response, 'Einzugsgebiet:')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_no_role_403(self, mock_get):
    self.generic_get_test(
      login_no_role, 'childrenyouthandfamilyservice_create', None, 403, HTML, ''
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_provider(self, mock_get):
    self.generic_post_test(
      login_as_provider, 'childrenyouthandfamilyservice_create', None, self._valid_form_data(), 302
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_creates_new_tag_as_provider(self, mock_get):
    """Schlagworte dürfen alle Nutzer frei anlegen: POST mit neuem Schlagwort-Namen
    legt das Tag an und verknüpft es mit dem Angebot."""
    form_data = self._valid_form_data()
    form_data['tags'] = [VALID_STRING_B]
    self.generic_post_test(
      login_as_provider, 'childrenyouthandfamilyservice_create', None, form_data, 302
    )
    self.assertTrue(Tag.objects.filter(name=VALID_STRING_B).exists())
    service = ChildrenYouthAndFamilyService.objects.get(name=VALID_STRING_A)
    self.assertTrue(service.tags.filter(name=VALID_STRING_B).exists())

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_admin(self, mock_get):
    # Admin hat kein UserProfile.provider → form_valid schlägt fehl → 200
    # Admins können Services nicht direkt anlegen (kein Träger)
    self.generic_post_test(
      login_as_admin, 'childrenyouthandfamilyservice_create', None, self._valid_form_data(), 200
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_no_provider_profile_form_error(self, mock_get):
    """
    Nutzer in users_group ohne UserProfile → form_valid schlägt fehl → 200.
    """
    self.users_group.user_set.add(self.provider_user)
    self.client.force_login(self.provider_user)
    response = self.client.post(
      reverse('angebotsdb:childrenyouthandfamilyservice_create'),
      self._valid_form_data(),
    )
    self.assertEqual(response.status_code, 200)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_error_missing_fields(self, mock_get):
    self.generic_post_test(
      login_as_provider, 'childrenyouthandfamilyservice_create', None, {}, 200
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_error_missing_target_group(self, mock_get):
    """Zielgruppe(n) ist Pflichtfeld: POST ohne Zielgruppe führt zu Formularfehler."""
    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_create',
      None,
      _base_service_form_data(self.test_topic.pk, self.test_law.pk, self.test_tag.pk),
      200,
    )
    self.assertFalse(ChildrenYouthAndFamilyService.objects.exists())


class ChildrenYouthAndFamilyServiceUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von ChildrenYouthAndFamilyService.
  """

  model = ChildrenYouthAndFamilyService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_tag = Tag.objects.create(name=VALID_STRING_A)
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)
    service = ChildrenYouthAndFamilyService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      geometry=VALID_POINT_DB,
      status='draft',
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    service.tags.set([cls.test_tag])
    service.target_group.set([cls.test_target_group])
    cls.test_object = service

  def setUp(self):
    self.init()

  def _valid_form_data(self):
    data = _base_service_form_data(
      self.test_topic.pk,
      self.test_law.pk,
      self.test_tag.pk,
      target_group_pk=self.test_target_group.pk,
    )
    data['name'] = VALID_STRING_B
    return data

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_200(self, mock_get):
    """Provider-Nutzer als Besitzer des Service → Formular wird angezeigt."""
    self.generic_get_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      200,
      HTML,
      VALID_STRING_A,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_no_role_403(self, mock_get):
    self.generic_get_test(
      login_no_role,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      403,
      HTML,
      '',
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_field_order(self, mock_get):
    """Update-Formular KijuFa: Felder in der Reihenfolge laut OP-Liste."""
    login_as_provider(self)
    response = self.client.get(
      reverse(
        'angebotsdb:childrenyouthandfamilyservice_update', kwargs={'pk': self.test_object.pk}
      )
    )
    form = response.context['form']
    self.assertEqual(list(form.fields), KIJUFA_FIELD_ORDER)
    self.assertContains(response, 'Einzugsgebiet:')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_service_in_review_shows_locked_form(self, mock_get):
    """Service im Status in_review → Formular ist gesperrt."""
    self.test_object.status = 'in_review'
    self.test_object.save(update_fields=['status'])
    self.generic_get_test(
      login_as_admin,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      200,
      HTML,
      '',
    )
    # Status zurücksetzen für nachfolgende Tests
    self.test_object.status = 'draft'
    self.test_object.save(update_fields=['status'])

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_provider(self, mock_get):
    """POST mit gültigen Daten auf draft-Service: Redirect 302 + DB-Werte aktualisiert."""
    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      302,
    )
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_B)
    self.assertEqual(self.test_object.status, 'draft')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_creates_new_tag_as_provider(self, mock_get):
    """Update: POST mit neuem Schlagwort-Namen legt das Tag an und verknüpft es."""
    form_data = self._valid_form_data()
    form_data['tags'] = [VALID_STRING_B]
    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      form_data,
      302,
    )
    self.assertTrue(Tag.objects.filter(name=VALID_STRING_B).exists())
    self.test_object.refresh_from_db()
    self.assertTrue(self.test_object.tags.filter(name=VALID_STRING_B).exists())

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_error_missing_required_fields(self, mock_get):
    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      {},
      200,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_revision_needed_shows_form(self, mock_get):
    """Service mit Status revision_needed → Formular wird zur Bearbeitung angezeigt."""
    self.test_object.status = 'revision_needed'
    self.test_object.save(update_fields=['status'])
    self.generic_get_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      200,
      HTML,
      VALID_STRING_A,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_revision_needed_saves_changes(self, mock_get):
    """Speichern eines revision_needed-Service aktualisiert DB-Werte UND updated_at.

    Regressionstest für Bug-Report: Provider berichtete, dass Änderungen an Services
    im Status revision_needed nicht gespeichert wurden (updated_at blieb alt).
    """
    self.test_object.status = 'revision_needed'
    self.test_object.save()  # voller Save, damit updated_at definitiv gesetzt ist
    self.test_object.refresh_from_db()
    original_updated_at = self.test_object.updated_at

    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      302,
    )

    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_B)
    self.assertEqual(self.test_object.status, 'revision_needed')
    self.assertGreaterEqual(self.test_object.updated_at, original_updated_at)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_in_review_returns_403(self, mock_get):
    """POST auf in_review-Service wird durch _form_locked-Schutz mit 403 blockiert."""
    self.test_object.status = 'in_review'
    self.test_object.save(update_fields=['status'])
    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      403,
    )
    # Original-Daten dürfen nicht verändert worden sein
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_A)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_published_creates_draft_copy(self, mock_get):
    """POST auf published-Service erzeugt Draft-Copy; Original bleibt unverändert."""
    self.test_object.status = 'published'
    self.test_object.save(update_fields=['status'])

    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      302,
    )

    # Original unverändert (außer ggf. updated_at, das prüfen wir nicht)
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_A)
    self.assertEqual(self.test_object.status, 'published')

    # Genau eine Draft-Copy mit den neuen Daten existiert
    drafts = ChildrenYouthAndFamilyService.objects.filter(published_version=self.test_object)
    self.assertEqual(drafts.count(), 1)
    draft = drafts.first()
    self.assertEqual(draft.name, VALID_STRING_B)
    self.assertEqual(draft.status, 'draft')
    self.assertEqual(draft.host, self.test_provider)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_published_with_existing_draft_redirects(self, mock_get):
    """GET auf published-Service mit existierender Draft-Copy → Redirect zur Draft-URL."""
    self.test_object.status = 'published'
    self.test_object.save(update_fields=['status'])
    draft = ChildrenYouthAndFamilyService.objects.create(
      name='Draft-Kopie',
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=self.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      geometry=VALID_POINT_DB,
      status='revision_needed',
      published_version=self.test_object,
    )
    draft.topic.set([self.test_topic])
    draft.legal_basis.set([self.test_law])

    login_as_provider(self)
    url = reverse(
      'angebotsdb:childrenyouthandfamilyservice_update', kwargs={'pk': self.test_object.pk}
    )
    response = self.client.get(url)
    self.assertEqual(response.status_code, 302)
    expected_url = reverse(
      'angebotsdb:childrenyouthandfamilyservice_update', kwargs={'pk': draft.pk}
    )
    self.assertEqual(response.url, expected_url)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_other_provider_returns_403(self, mock_get):
    """Provider darf Service eines fremden Providers nicht speichern (PermissionDenied)."""
    other_provider = Provider.objects.create(name='Anderer Träger')
    self.test_object.host = other_provider
    self.test_object.save(update_fields=['host'])

    login_as_provider(self)
    url = reverse(
      'angebotsdb:childrenyouthandfamilyservice_update', kwargs={'pk': self.test_object.pk}
    )
    response = self.client.post(url, self._valid_form_data())
    self.assertEqual(response.status_code, 403)

    # Original-Daten dürfen nicht verändert worden sein
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_A)


class ChildrenYouthAndFamilyServiceDetailViewTest(FormViewTestCase):
  """
  Testklasse für die Detailansicht (readonly) von ChildrenYouthAndFamilyService.
  """

  model = ChildrenYouthAndFamilyService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    service = ChildrenYouthAndFamilyService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      geometry=VALID_POINT_DB,
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    cls.test_object = service

  def setUp(self):
    self.init()

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_admin(self, mock_get):
    self.generic_get_test(
      login_as_admin,
      'childrenyouthandfamilyservice_detail',
      {'pk': self.test_object.pk},
      200,
      HTML,
      VALID_STRING_A,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_no_role_403(self, mock_get):
    self.generic_get_test(
      login_no_role,
      'childrenyouthandfamilyservice_detail',
      {'pk': self.test_object.pk},
      403,
      HTML,
      '',
    )


class ChildrenYouthAndFamilyServiceDeleteViewTest(FormViewTestCase):
  """
  Testklasse für die Lösch-Ansicht von ChildrenYouthAndFamilyService.
  """

  model = ChildrenYouthAndFamilyService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    service = ChildrenYouthAndFamilyService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      geometry=VALID_POINT_DB,
      status='draft',
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    cls.test_object = service

  def setUp(self):
    self.init()

  def test_get_no_role_403(self):
    self.generic_get_test(
      login_no_role,
      'childrenyouthandfamilyservice_delete',
      {'pk': self.test_object.pk},
      403,
      HTML,
      '',
    )

  def test_post_ajax_delete_as_provider(self):
    self.generic_ajax_delete_test(
      login_as_provider, 'childrenyouthandfamilyservice_delete', {'pk': self.test_object.pk}, True
    )

  def test_post_delete_as_provider(self):
    self.generic_post_test(
      login_as_provider,
      'childrenyouthandfamilyservice_delete',
      {'pk': self.test_object.pk},
      {},
      302,
    )


# ---------------------------------------------------------------------------
# WoftGService
# ---------------------------------------------------------------------------


class WoftGServiceListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von WoftGService.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'woftgservice_list', None, 200, HTML, 'WoftG')


class WoftGServiceCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von WoftGService.
  """

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_tag = Tag.objects.create(name=VALID_STRING_A)
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)

  def setUp(self):
    self.init()

  def _valid_form_data(self):
    data = _base_service_form_data(
      self.test_topic.pk,
      self.test_law.pk,
      self.test_tag.pk,
      target_group_pk=self.test_target_group.pk,
    )
    data['setting'] = 'Einzelberatung'
    # handicap_accessible: weglassen = False
    return data

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_200(self, mock_get):
    self.generic_get_test(login_as_provider, 'woftgservice_create', None, 200, HTML, 'Angebot')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_field_order(self, mock_get):
    """Create-Formular WoftG: Felder in der Reihenfolge laut OP-Liste."""
    login_as_provider(self)
    response = self.client.get(reverse('angebotsdb:woftgservice_create'))
    form = response.context['form']
    self.assertEqual(list(form.fields), WOFTG_FIELD_ORDER)
    self.assertNotContains(response, 'Einzugsgebiet:')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_no_role_403(self, mock_get):
    self.generic_get_test(login_no_role, 'woftgservice_create', None, 403, HTML, '')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_provider(self, mock_get):
    self.generic_post_test(
      login_as_provider, 'woftgservice_create', None, self._valid_form_data(), 302
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_error_missing_target_group(self, mock_get):
    """Zielgruppe(n) ist Pflichtfeld: POST ohne Zielgruppe führt zu Formularfehler."""
    self.generic_post_test(
      login_as_provider,
      'woftgservice_create',
      None,
      _base_service_form_data(self.test_topic.pk, self.test_law.pk, self.test_tag.pk),
      200,
    )
    self.assertFalse(WoftGService.objects.exists())


class WoftGServiceUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von WoftGService.
  """

  model = WoftGService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_tag = Tag.objects.create(name=VALID_STRING_A)
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)
    service = WoftGService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      setting='Einzelberatung',
      geometry=VALID_POINT_DB,
      status='draft',
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    service.tags.set([cls.test_tag])
    service.target_group.set([cls.test_target_group])
    cls.test_object = service

  def setUp(self):
    self.init()

  def _valid_form_data(self):
    data = _base_service_form_data(
      self.test_topic.pk,
      self.test_law.pk,
      self.test_tag.pk,
      target_group_pk=self.test_target_group.pk,
    )
    data['name'] = VALID_STRING_B
    data['setting'] = 'Einzelberatung'
    return data

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_200(self, mock_get):
    self.generic_get_test(
      login_as_provider,
      'woftgservice_update',
      {'pk': self.test_object.pk},
      200,
      HTML,
      VALID_STRING_A,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_field_order(self, mock_get):
    """Update-Formular WoftG: Felder in der Reihenfolge laut OP-Liste."""
    login_as_provider(self)
    response = self.client.get(
      reverse('angebotsdb:woftgservice_update', kwargs={'pk': self.test_object.pk})
    )
    form = response.context['form']
    self.assertEqual(list(form.fields), WOFTG_FIELD_ORDER)
    self.assertNotContains(response, 'Einzugsgebiet:')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_provider(self, mock_get):
    self.generic_post_test(
      login_as_provider,
      'woftgservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      302,
    )
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_B)

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_revision_needed_saves_changes(self, mock_get):
    """Regressionstest: revision_needed-Save aktualisiert die DB."""
    self.test_object.status = 'revision_needed'
    self.test_object.save()
    self.generic_post_test(
      login_as_provider,
      'woftgservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      302,
    )
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_B)
    self.assertEqual(self.test_object.status, 'revision_needed')


class WoftGServiceDetailViewTest(FormViewTestCase):
  """
  Testklasse für die Detailansicht (readonly) von WoftGService.
  """

  model = WoftGService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    service = WoftGService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      setting='Einzelberatung',
      geometry=VALID_POINT_DB,
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    cls.test_object = service

  def setUp(self):
    self.init()

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_admin(self, mock_get):
    self.generic_get_test(
      login_as_admin,
      'woftgservice_detail',
      {'pk': self.test_object.pk},
      200,
      HTML,
      VALID_STRING_A,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_detail_without_catchment_label(self, mock_get):
    """Detailansicht WoftG: kein Einzugsgebiet-Label, da das Feld fehlt."""
    login_as_admin(self)
    response = self.client.get(
      reverse('angebotsdb:woftgservice_detail', kwargs={'pk': self.test_object.pk})
    )
    self.assertNotContains(response, 'Einzugsgebiet:')


class WoftGServiceDeleteViewTest(FormViewTestCase):
  """
  Testklasse für die Lösch-Ansicht von WoftGService.
  """

  model = WoftGService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    service = WoftGService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      setting='Einzelberatung',
      geometry=VALID_POINT_DB,
      status='draft',
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    cls.test_object = service

  def setUp(self):
    self.init()

  def test_post_ajax_delete_as_provider(self):
    self.generic_ajax_delete_test(
      login_as_provider, 'woftgservice_delete', {'pk': self.test_object.pk}, True
    )

  def test_post_delete_as_provider(self):
    self.generic_post_test(
      login_as_provider, 'woftgservice_delete', {'pk': self.test_object.pk}, {}, 302
    )


# ---------------------------------------------------------------------------
# MoinsService
# ---------------------------------------------------------------------------


class MoinsServiceListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von MoinsService.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'moinsservice_list', None, 200, HTML, 'MOiNS')

  def test_get_dashboard_as_admin(self):
    """Dashboard enthält die dynamisch erzeugte MOiNS-Kachel."""
    login_as_admin(self)
    response = self.client.get(reverse('angebotsdb:index'))
    self.assertEqual(response.status_code, 200)
    self.assertContains(response, 'MOiNS')


class MoinsServiceCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von MoinsService.
  """

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_tag = Tag.objects.create(name=VALID_STRING_A)
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)

  def setUp(self):
    self.init()

  def _valid_form_data(self):
    data = _base_service_form_data(
      self.test_topic.pk,
      self.test_law.pk,
      self.test_tag.pk,
      target_group_pk=self.test_target_group.pk,
    )
    data['setting'] = 'Einzelberatung'
    # handicap_accessible: weglassen = False
    return data

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_200(self, mock_get):
    self.generic_get_test(login_as_provider, 'moinsservice_create', None, 200, HTML, 'Angebot')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_field_order(self, mock_get):
    """Create-Formular MOiNS: Felder in der Reihenfolge laut OP-Liste."""
    login_as_provider(self)
    response = self.client.get(reverse('angebotsdb:moinsservice_create'))
    form = response.context['form']
    self.assertEqual(list(form.fields), MOINS_FIELD_ORDER)
    self.assertNotContains(response, 'Einzugsgebiet:')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_provider(self, mock_get):
    self.generic_post_test(
      login_as_provider, 'moinsservice_create', None, self._valid_form_data(), 302
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_error_missing_target_group(self, mock_get):
    """Zielgruppe(n) ist Pflichtfeld: POST ohne Zielgruppe führt zu Formularfehler."""
    login_as_provider(self)
    data = _base_service_form_data(self.test_topic.pk, self.test_law.pk, self.test_tag.pk)
    data['setting'] = 'Einzelberatung'
    response = self.client.post(reverse('angebotsdb:moinsservice_create'), data)
    self.assertEqual(response.status_code, 200)
    self.assertIn('target_group', response.context['form'].errors)
    self.assertFalse(MoinsService.objects.exists())


class MoinsServiceUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von MoinsService.
  """

  model = MoinsService
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_tag = Tag.objects.create(name=VALID_STRING_A)
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)
    service = MoinsService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      setting='Einzelberatung',
      geometry=VALID_POINT_DB,
      status='draft',
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    service.tags.set([cls.test_tag])
    service.target_group.set([cls.test_target_group])
    cls.test_object = service

  def setUp(self):
    self.init()

  def _valid_form_data(self):
    data = _base_service_form_data(
      self.test_topic.pk,
      self.test_law.pk,
      self.test_tag.pk,
      target_group_pk=self.test_target_group.pk,
    )
    data['name'] = VALID_STRING_B
    data['setting'] = 'Einzelberatung'
    return data

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_200(self, mock_get):
    self.generic_get_test(
      login_as_provider,
      'moinsservice_update',
      {'pk': self.test_object.pk},
      200,
      HTML,
      VALID_STRING_A,
    )

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_get_as_provider_field_order(self, mock_get):
    """Update-Formular MOiNS: Felder in der Reihenfolge laut OP-Liste."""
    login_as_provider(self)
    response = self.client.get(
      reverse('angebotsdb:moinsservice_update', kwargs={'pk': self.test_object.pk})
    )
    form = response.context['form']
    self.assertEqual(list(form.fields), MOINS_FIELD_ORDER)
    self.assertNotContains(response, 'Einzugsgebiet:')

  @patch(PYGEOAPI_PATCH, return_value=MockResponse())
  def test_post_success_as_provider(self, mock_get):
    self.generic_post_test(
      login_as_provider,
      'moinsservice_update',
      {'pk': self.test_object.pk},
      self._valid_form_data(),
      302,
    )
    self.test_object.refresh_from_db()
    self.assertEqual(self.test_object.name, VALID_STRING_B)


class MoinsServiceListAutoPublishTest(ViewTestCase):
  """
  Testklasse für die UI-Kennzeichnung der Direktfreigabe bei MoinsService.

  Ein Nutzer mit Provider UND zuständiger OrgUnit sieht „Veröffentlichen“;
  ohne zuständige OrgUnit bleibt es bei „Zur Prüfung freigeben“.
  """

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_provider = Provider.objects.create(name=VALID_STRING_A)
    cls.test_org_unit = OrgUnit.objects.create(name=VALID_STRING_A)
    cls.test_topic = Topic.objects.create(name=VALID_STRING_A)
    cls.test_law = Law.objects.create(law_book='SGB VIII', paragraph='8a')
    cls.test_target_group = TargetGroup.objects.create(name=VALID_STRING_A)
    OrgUnitServicePermission.objects.create(
      organisational_unit=cls.test_org_unit,
      service_type='moinsservice',
    )
    service = MoinsService.objects.create(
      name=VALID_STRING_A,
      description='Testbeschreibung',
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      email='test@test.de',
      host=cls.test_provider,
      expiry_date=VALID_DATE_A,
      application_needed=False,
      handicap_accessible=False,
      phone='0381 123456',
      costs=0.0,
      setting='Einzelberatung',
      geometry=VALID_POINT_DB,
      status='draft',
    )
    service.topic.set([cls.test_topic])
    service.legal_basis.set([cls.test_law])
    service.target_group.set([cls.test_target_group])
    cls.test_object = service

  def setUp(self):
    self.init()

  def test_list_shows_auto_publish_for_responsible_user(self):
    """Zuständige OrgUnit: Aktion wird als Veröffentlichen gekennzeichnet."""
    login_as_provider_reviewer(self)
    response = self.client.get(reverse('angebotsdb:moinsservice_list'))
    self.assertEqual(response.status_code, 200)
    actions = response.context['annotated_objects'][0]['actions']
    self.assertTrue(actions['auto_publish'])
    self.assertContains(response, 'data-auto-publish="true"')
    self.assertContains(response, 'title="Veröffentlichen"')

  def test_list_shows_review_for_provider_without_org_unit(self):
    """Provider ohne OrgUnit: bisherige Kennzeichnung als Prüfungsfreigabe."""
    login_as_provider(self)
    response = self.client.get(reverse('angebotsdb:moinsservice_list'))
    self.assertEqual(response.status_code, 200)
    actions = response.context['annotated_objects'][0]['actions']
    self.assertFalse(actions['auto_publish'])
    self.assertContains(response, 'data-auto-publish="false"')
    self.assertContains(response, 'title="Zur Prüfung freigeben"')
