from django.contrib.auth.models import User
from django.urls import reverse

from angebotsdb.models.base import (
  Law,
  OrgUnit,
  Provider,
  Tag,
  TargetGroup,
  Topic,
  UserProfile,
)

from ..abstract import FormViewTestCase, ViewTestCase
from ..constant_vars import (
  USERNAME,
  USERNAME_PROVIDER,
  USERNAME_REVIEWER,
  VALID_GEOJSON_4326,
  VALID_POINT_DB,
  VALID_STRING_A,
  VALID_STRING_B,
  VALID_ZIP,
)
from ..functions import login_as_admin, login_as_provider, login_no_role

HTML = 'text/html; charset=utf-8'


# ---------------------------------------------------------------------------
# Topic
# ---------------------------------------------------------------------------


class TopicListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von Topic.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'topic_list', None, 200, HTML, 'Lebenslage')

  def test_get_no_role(self):
    # Eingeloggt ohne Gruppe → kein is_angebotsdb_user → PermissionDenied in get_form_class
    # Die Liste selbst hat kein eigenes Permission-Gate in dispatch,
    # aber die Template-Darstellung zeigt je nach Rechten unterschiedliche Inhalte.
    # Wir prüfen nur, dass die Seite überhaupt gerendert wird.
    self.generic_get_test(login_no_role, 'topic_list', None, 200, HTML, '')


class TopicCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von Topic.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'topic_create', None, 200, HTML, 'Lebenslage')

  def test_get_no_role_403(self):
    # GenericCreateView.get_form_class wirft PermissionDenied → 403
    self.generic_get_test(login_no_role, 'topic_create', None, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'topic_create', None, {'name': VALID_STRING_A}, 302)

  def test_post_error_missing_name(self):
    self.generic_post_test(login_as_admin, 'topic_create', None, {}, 200)


class TopicUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von Topic.
  """

  model = Topic
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'topic_update', {'pk': self.test_object.pk}, 200, HTML, VALID_STRING_A
    )

  def test_get_no_role_403(self):
    # GenericUpdateView.dispatch gibt HttpResponseForbidden zurück → 403
    self.generic_get_test(
      login_no_role, 'topic_update', {'pk': self.test_object.pk}, 403, HTML, ''
    )

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin, 'topic_update', {'pk': self.test_object.pk}, {'name': VALID_STRING_B}, 302
    )

  def test_post_error_missing_name(self):
    self.generic_post_test(login_as_admin, 'topic_update', {'pk': self.test_object.pk}, {}, 200)


class TopicDeleteViewTest(FormViewTestCase):
  """
  Testklasse für die Lösch-Ansicht von Topic.
  """

  model = Topic
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_get_no_role_403(self):
    self.generic_get_test(
      login_no_role, 'topic_delete', {'pk': self.test_object.pk}, 403, HTML, ''
    )

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'topic_delete', {'pk': self.test_object.pk}, {}, 302)

  def test_post_ajax_delete_as_admin(self):
    self.generic_ajax_delete_test(
      login_as_admin, 'topic_delete', {'pk': self.test_object.pk}, True
    )


# ---------------------------------------------------------------------------
# Law
# ---------------------------------------------------------------------------


class LawListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von Law.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'law_list', None, 200, HTML, 'Gesetz')


class LawCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von Law.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'law_create', None, 200, HTML, 'Gesetz')

  def test_get_no_role_403(self):
    self.generic_get_test(login_no_role, 'law_create', None, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin, 'law_create', None, {'law_book': 'SGB VIII', 'paragraph': '8a'}, 302
    )

  def test_post_error_missing_fields(self):
    self.generic_post_test(login_as_admin, 'law_create', None, {}, 200)


class LawUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von Law.
  """

  model = Law
  attributes_values_db_initial = {'law_book': 'SGB VIII', 'paragraph': '8a'}

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'law_update', {'pk': self.test_object.pk}, 200, HTML, 'SGB VIII'
    )

  def test_get_no_role_403(self):
    self.generic_get_test(login_no_role, 'law_update', {'pk': self.test_object.pk}, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin,
      'law_update',
      {'pk': self.test_object.pk},
      {'law_book': 'BGB', 'paragraph': '123'},
      302,
    )

  def test_post_error_missing_fields(self):
    self.generic_post_test(login_as_admin, 'law_update', {'pk': self.test_object.pk}, {}, 200)


class LawDeleteViewTest(FormViewTestCase):
  """
  Testklasse für die Lösch-Ansicht von Law.
  """

  model = Law
  attributes_values_db_initial = {'law_book': 'SGB VIII', 'paragraph': '8a'}

  def setUp(self):
    self.init()

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'law_delete', {'pk': self.test_object.pk}, {}, 302)

  def test_post_ajax_delete_as_admin(self):
    self.generic_ajax_delete_test(login_as_admin, 'law_delete', {'pk': self.test_object.pk}, True)


# ---------------------------------------------------------------------------
# Provider (Träger)
# ---------------------------------------------------------------------------


class ProviderListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von Provider.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'provider_list', None, 200, HTML, 'Träger')


class ProviderCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von Provider (nur Admin).
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'provider_create', None, 200, HTML, 'Träger')

  def test_get_as_admin_without_catchment_label(self):
    """Provider-Formular: kein Einzugsgebiet-Label, da das Feld fehlt."""
    login_as_admin(self)
    response = self.client.get(reverse('angebotsdb:provider_create'))
    self.assertNotContains(response, 'Einzugsgebiet:')

  def test_get_no_role_403(self):
    self.generic_get_test(login_no_role, 'provider_create', None, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin,
      'provider_create',
      None,
      {
        'name': VALID_STRING_A,
        'street': 'Teststraße 1',
        'zip': str(VALID_ZIP),
        'city': 'Rostock',
        'geometry': VALID_GEOJSON_4326,
      },
      302,
    )

  def test_post_error_missing_geometry(self):
    # Kein Adress-Vorschlag ausgewählt (fehlende Geometrie) → Fehler
    self.generic_post_test(login_as_admin, 'provider_create', None, {'name': VALID_STRING_A}, 200)

  def test_post_error_missing_name(self):
    self.generic_post_test(login_as_admin, 'provider_create', None, {}, 200)


class ProviderUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von Provider.
  """

  model = Provider
  create_test_object_in_classmethod = False

  @classmethod
  def setUpTestData(cls):
    cls.admin_user = User.objects.create_user(username=USERNAME)
    cls.provider_user = User.objects.create_user(username=USERNAME_PROVIDER)
    cls.reviewer_user = User.objects.create_user(username=USERNAME_REVIEWER)
    cls.test_object = Provider.objects.create(
      name=VALID_STRING_A,
      street='Teststraße 1',
      zip=VALID_ZIP,
      city='Rostock',
      geometry=VALID_POINT_DB,
    )

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'provider_update', {'pk': self.test_object.pk}, 200, HTML, VALID_STRING_A
    )

  def test_get_as_admin_without_catchment_label(self):
    """Provider-Formular: kein Einzugsgebiet-Label, da das Feld fehlt."""
    login_as_admin(self)
    response = self.client.get(
      reverse('angebotsdb:provider_update', kwargs={'pk': self.test_object.pk})
    )
    self.assertNotContains(response, 'Einzugsgebiet:')

  def test_get_no_role_403(self):
    self.generic_get_test(
      login_no_role, 'provider_update', {'pk': self.test_object.pk}, 403, HTML, ''
    )

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin,
      'provider_update',
      {'pk': self.test_object.pk},
      {
        'name': VALID_STRING_B,
        'street': 'Neue Straße 5',
        'zip': str(VALID_ZIP),
        'city': 'Rostock',
        'geometry': VALID_GEOJSON_4326,
      },
      302,
    )

  def test_post_success_without_geometry_in_post_keeps_existing(self):
    # Wenn kein geometry-Feld im POST (aber DB hat gültige Geometrie) → OK
    self.generic_post_test(
      login_as_admin,
      'provider_update',
      {'pk': self.test_object.pk},
      {'name': VALID_STRING_B},
      302,
    )


class ProviderDeleteViewTest(FormViewTestCase):
  """
  Testklasse für die Lösch-Ansicht von Provider.
  """

  model = Provider
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'provider_delete', {'pk': self.test_object.pk}, {}, 302)

  def test_post_ajax_delete_as_admin(self):
    self.generic_ajax_delete_test(
      login_as_admin, 'provider_delete', {'pk': self.test_object.pk}, True
    )


# ---------------------------------------------------------------------------
# OrgUnit
# ---------------------------------------------------------------------------


class OrgUnitListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von OrgUnit.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'orgunit_list', None, 200, HTML, 'Organisationseinheit')

  def test_get_as_provider_403(self):
    self.test_provider = Provider.objects.create(name=VALID_STRING_A)
    self.generic_get_test(login_as_provider, 'orgunit_list', None, 403, HTML, '')


class OrgUnitCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von OrgUnit.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'orgunit_create', None, 200, HTML, 'Organisationseinheit'
    )

  def test_get_no_role_403(self):
    self.generic_get_test(login_no_role, 'orgunit_create', None, 403, HTML, '')

  def test_get_as_provider_403(self):
    self.test_provider = Provider.objects.create(name=VALID_STRING_A)
    self.generic_get_test(login_as_provider, 'orgunit_create', None, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'orgunit_create', None, {'name': VALID_STRING_A}, 302)

  def test_post_error_missing_name(self):
    self.generic_post_test(login_as_admin, 'orgunit_create', None, {}, 200)


class OrgUnitUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von OrgUnit.
  """

  model = OrgUnit
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'orgunit_update', {'pk': self.test_object.pk}, 200, HTML, VALID_STRING_A
    )

  def test_get_no_role_403(self):
    self.generic_get_test(
      login_no_role, 'orgunit_update', {'pk': self.test_object.pk}, 403, HTML, ''
    )

  def test_get_as_provider_403(self):
    self.test_provider = Provider.objects.create(name=VALID_STRING_B)
    self.generic_get_test(
      login_as_provider, 'orgunit_update', {'pk': self.test_object.pk}, 403, HTML, ''
    )

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin, 'orgunit_update', {'pk': self.test_object.pk}, {'name': VALID_STRING_B}, 302
    )


class OrgUnitDeleteViewTest(FormViewTestCase):
  """
  Testklasse für die Lösch-Ansicht von OrgUnit.
  """

  model = OrgUnit
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'orgunit_delete', {'pk': self.test_object.pk}, {}, 302)

  def test_post_ajax_delete_as_admin(self):
    self.generic_ajax_delete_test(
      login_as_admin, 'orgunit_delete', {'pk': self.test_object.pk}, True
    )


class OrgUnitServicePermissionViewTest(ViewTestCase):
  """
  Testklasse für die Verwaltung von OrgUnitServicePermission.
  """

  def setUp(self):
    self.init()
    self.test_org_unit = OrgUnit.objects.create(name=VALID_STRING_A)

  def test_list_as_admin(self):
    self.generic_get_test(
      login_as_admin,
      'orgunitservicepermission_list',
      None,
      200,
      HTML,
      'OE-Angebot',
    )

  def test_create_as_provider_403(self):
    """Träger-Nutzer dürfen keine OE-Angebot-Berechtigungen anlegen."""
    self.test_provider = Provider.objects.create(name=VALID_STRING_A)
    self.generic_get_test(
      login_as_provider,
      'orgunitservicepermission_create',
      None,
      403,
      HTML,
      '',
    )


# ---------------------------------------------------------------------------
# Tag
# ---------------------------------------------------------------------------


class TagListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von Tag.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'tag_list', None, 200, HTML, 'Schlagwort')


class TagCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von Tag.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'tag_create', None, 200, HTML, 'Schlagwort')

  def test_get_no_role_403(self):
    self.generic_get_test(login_no_role, 'tag_create', None, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(login_as_admin, 'tag_create', None, {'name': VALID_STRING_A}, 302)


class TagUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von Tag.
  """

  model = Tag
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'tag_update', {'pk': self.test_object.pk}, 200, HTML, VALID_STRING_A
    )

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin, 'tag_update', {'pk': self.test_object.pk}, {'name': VALID_STRING_B}, 302
    )


# ---------------------------------------------------------------------------
# TargetGroup
# ---------------------------------------------------------------------------


class TargetGroupListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von TargetGroup.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'targetgroup_list', None, 200, HTML, 'Zielgruppe')


class TargetGroupCreateViewTest(ViewTestCase):
  """
  Testklasse für die Erstell-Ansicht von TargetGroup.
  """

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(login_as_admin, 'targetgroup_create', None, 200, HTML, 'Zielgruppe')

  def test_get_no_role_403(self):
    self.generic_get_test(login_no_role, 'targetgroup_create', None, 403, HTML, '')

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin, 'targetgroup_create', None, {'name': VALID_STRING_A}, 302
    )


class TargetGroupUpdateViewTest(FormViewTestCase):
  """
  Testklasse für die Bearbeitungs-Ansicht von TargetGroup.
  """

  model = TargetGroup
  attributes_values_db_initial = {'name': VALID_STRING_A}

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin, 'targetgroup_update', {'pk': self.test_object.pk}, 200, HTML, VALID_STRING_A
    )

  def test_post_success(self):
    self.generic_post_test(
      login_as_admin,
      'targetgroup_update',
      {'pk': self.test_object.pk},
      {'name': VALID_STRING_B},
      302,
    )


# ---------------------------------------------------------------------------
# UserProfile
# ---------------------------------------------------------------------------


class UserProfileListViewTest(ViewTestCase):
  """
  Testklasse für die Listen-Ansicht von UserProfile.
  """

  @classmethod
  def setUpTestData(cls):
    super().setUpTestData()
    # Vollnamen setzen, um zu prüfen, dass die Liste sie anzeigt
    cls.admin_user.first_name = 'Erika'
    cls.admin_user.last_name = 'Musterfrau'
    cls.admin_user.save(update_fields=['first_name', 'last_name'])
    cls.test_object = UserProfile.objects.create(user_id=cls.admin_user.id)

  def setUp(self):
    self.init()

  def test_get_as_admin(self):
    self.generic_get_test(
      login_as_admin,
      'userprofile_list',
      None,
      200,
      HTML,
      f'{USERNAME} (Erika Musterfrau)',
    )

  def test_get_without_full_name_shows_username(self):
    # Nutzer ohne Vor-/Nachname → nur der Benutzername
    self.provider_user.first_name = ''
    self.provider_user.last_name = ''
    self.provider_user.save(update_fields=['first_name', 'last_name'])
    UserProfile.objects.create(user_id=self.provider_user.id)
    self.generic_get_test(login_as_admin, 'userprofile_list', None, 200, HTML, USERNAME_PROVIDER)


class UserProfileFormViewTest(FormViewTestCase):
  """
  Testklasse für die Erstell- und Bearbeitungs-Ansicht von UserProfile.
  """

  model = UserProfile
  # Testobjekt erst in setUp anlegen, da es eine real existierende User-ID benötigt
  create_test_object_in_classmethod = False

  def setUp(self):
    self.init()
    self.test_object = UserProfile.objects.create(user_id=self.admin_user.id)

  def test_create_form_excludes_receive_email_notifications(self):
    # receive_email_notifications stellt der Nutzer selbst über die Einstellungsseite ein
    login_as_admin(self)
    response = self.client.get(reverse('angebotsdb:userprofile_create'))
    self.assertEqual(response.status_code, 200)
    self.assertNotIn('receive_email_notifications', response.context['form'].fields)

  def test_update_form_excludes_receive_email_notifications(self):
    # receive_email_notifications stellt der Nutzer selbst über die Einstellungsseite ein
    login_as_admin(self)
    response = self.client.get(
      reverse('angebotsdb:userprofile_update', kwargs={'pk': self.test_object.pk})
    )
    self.assertEqual(response.status_code, 200)
    self.assertNotIn('receive_email_notifications', response.context['form'].fields)

  def test_create_as_provider_403(self):
    """Träger-Nutzer dürfen keine Benutzerprofile anlegen."""
    self.test_provider = Provider.objects.create(name=VALID_STRING_A)
    self.generic_get_test(login_as_provider, 'userprofile_create', None, 403, HTML, '')

  def test_update_as_provider_403(self):
    """Träger-Nutzer dürfen keine Benutzerprofile bearbeiten."""
    self.test_provider = Provider.objects.create(name=VALID_STRING_A)
    self.generic_get_test(
      login_as_provider,
      'userprofile_update',
      {'pk': self.test_object.pk},
      403,
      HTML,
      '',
    )
