"""Tests unitarios para los modelos de la app accounts."""
from django.test import TestCase
from django.contrib.auth.models import User
from accounts.models import Profile


class ProfileModelTest(TestCase):
    """Tests para el modelo Profile y su señal de creación automática."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )

    # --- Señal de creación automática ---

    def test_profile_created_automatically_with_user(self):
        """El perfil se crea automáticamente al crear un usuario."""
        self.assertTrue(Profile.objects.filter(user=self.user).exists())

    def test_only_one_profile_per_user(self):
        """No se crean perfiles duplicados al guardar el usuario repetidamente."""
        self.user.save()
        self.user.save()
        self.assertEqual(Profile.objects.filter(user=self.user).count(), 1)

    def test_profile_deleted_when_user_deleted(self):
        """El perfil se elimina en cascada cuando el usuario es eliminado."""
        profile_id = self.user.profile.id
        self.user.delete()
        self.assertFalse(Profile.objects.filter(id=profile_id).exists())

    # --- Método __str__ ---

    def test_profile_str(self):
        """El __str__ devuelve 'Perfil de <username>'."""
        self.assertEqual(str(self.user.profile), f'Perfil de {self.user.username}')

    # --- Valores por defecto ---

    def test_bio_is_empty_by_default(self):
        """El campo bio está vacío por defecto."""
        self.assertEqual(self.user.profile.bio, '')

    def test_avatar_is_empty_by_default(self):
        """El campo avatar está vacío por defecto."""
        self.assertFalse(self.user.profile.avatar)

    def test_created_at_is_set_on_creation(self):
        """El campo created_at se asigna automáticamente al crear el perfil."""
        self.assertIsNotNone(self.user.profile.created_at)

    def test_updated_at_changes_on_save(self):
        """El campo updated_at se actualiza al guardar el perfil."""
        profile = self.user.profile
        old_updated = profile.updated_at
        profile.bio = 'Bio actualizada'
        profile.save()
        self.assertGreaterEqual(profile.updated_at, old_updated)

    # --- Relación con User ---

    def test_profile_one_to_one_with_user(self):
        """El perfil apunta al usuario correcto."""
        self.assertEqual(self.user.profile.user, self.user)

    def test_profile_accessible_via_related_name(self):
        """El perfil es accesible mediante user.profile."""
        self.assertIsInstance(self.user.profile, Profile)

    # --- Meta del modelo ---

    def test_verbose_name(self):
        """El verbose_name del modelo es 'Perfil'."""
        self.assertEqual(Profile._meta.verbose_name, 'Perfil')

    def test_verbose_name_plural(self):
        """El verbose_name_plural del modelo es 'Perfiles'."""
        self.assertEqual(Profile._meta.verbose_name_plural, 'Perfiles')

    # --- Persistencia ---

    def test_bio_can_be_updated(self):
        """La bio del perfil puede ser actualizada y persistida."""
        profile = self.user.profile
        profile.bio = 'Soy un tester de software.'
        profile.save()
        profile.refresh_from_db()
        self.assertEqual(profile.bio, 'Soy un tester de software.')
