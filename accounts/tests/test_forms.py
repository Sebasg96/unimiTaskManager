"""Tests unitarios para los formularios de la app accounts."""
from django.test import TestCase
from django.contrib.auth.models import User
from accounts.forms import UserRegistrationForm, UserUpdateForm, ProfileUpdateForm


class UserRegistrationFormTest(TestCase):
    """Tests para el formulario de registro de nuevos usuarios."""

    def setUp(self):
        self.valid_data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }

    def test_valid_form(self):
        """El formulario es válido con datos correctos."""
        form = UserRegistrationForm(data=self.valid_data)
        self.assertTrue(form.is_valid())

    def test_duplicate_email_raises_error(self):
        """El formulario rechaza un email ya registrado."""
        User.objects.create_user(
            username='existing',
            email='newuser@example.com',
            password='pass123',
        )
        form = UserRegistrationForm(data=self.valid_data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_duplicate_email_error_message(self):
        """El mensaje de error de email duplicado es informativo."""
        User.objects.create_user(username='existing', email='newuser@example.com', password='pass')
        form = UserRegistrationForm(data=self.valid_data)
        form.is_valid()
        self.assertIn('Ya existe un usuario con este correo', form.errors['email'][0])

    def test_password_mismatch_is_invalid(self):
        """El formulario rechaza contraseñas que no coinciden."""
        data = {**self.valid_data, 'password2': 'OtroPassword999!'}
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())

    def test_missing_email_is_invalid(self):
        """El campo email es obligatorio."""
        data = {**self.valid_data, 'email': ''}
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_missing_username_is_invalid(self):
        """El campo username es obligatorio."""
        data = {**self.valid_data, 'username': ''}
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())

    def test_invalid_email_format_is_invalid(self):
        """El formulario rechaza emails con formato incorrecto."""
        data = {**self.valid_data, 'email': 'no-es-un-email'}
        form = UserRegistrationForm(data=data)
        self.assertFalse(form.is_valid())

    def test_fields_included(self):
        """El formulario incluye los campos correctos."""
        form = UserRegistrationForm()
        for field in ['username', 'email', 'password1', 'password2']:
            self.assertIn(field, form.fields)


class UserUpdateFormTest(TestCase):
    """Tests para el formulario de actualización de datos de usuario."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )
        self.valid_data = {
            'first_name': 'Juan',
            'last_name': 'Pérez',
            'email': 'juan@example.com',
        }

    def test_valid_form(self):
        """El formulario es válido con datos completos."""
        form = UserUpdateForm(data=self.valid_data, instance=self.user)
        self.assertTrue(form.is_valid())

    def test_first_and_last_name_optional(self):
        """Nombre y apellido son opcionales."""
        data = {'first_name': '', 'last_name': '', 'email': 'test@example.com'}
        form = UserUpdateForm(data=data, instance=self.user)
        self.assertTrue(form.is_valid())

    def test_email_is_required(self):
        """El email es obligatorio en el formulario de actualización."""
        data = {**self.valid_data, 'email': ''}
        form = UserUpdateForm(data=data, instance=self.user)
        self.assertFalse(form.is_valid())

    def test_form_saves_changes(self):
        """El formulario guarda los cambios en el usuario."""
        form = UserUpdateForm(data=self.valid_data, instance=self.user)
        self.assertTrue(form.is_valid())
        form.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Juan')
        self.assertEqual(self.user.last_name, 'Pérez')

    def test_fields_included(self):
        """El formulario incluye first_name, last_name y email."""
        form = UserUpdateForm()
        for field in ['first_name', 'last_name', 'email']:
            self.assertIn(field, form.fields)


class ProfileUpdateFormTest(TestCase):
    """Tests para el formulario de actualización del perfil extendido."""

    def test_valid_form_with_bio(self):
        """El formulario es válido con una bio."""
        form = ProfileUpdateForm(data={'bio': 'Desarrollador de software.'})
        self.assertTrue(form.is_valid())

    def test_empty_bio_is_valid(self):
        """El formulario es válido sin bio (campo opcional)."""
        form = ProfileUpdateForm(data={'bio': ''})
        self.assertTrue(form.is_valid())

    def test_bio_widget_is_textarea(self):
        """El widget del campo bio es un Textarea."""
        from django import forms
        form = ProfileUpdateForm()
        self.assertIsInstance(form.fields['bio'].widget, forms.Textarea)

    def test_fields_included(self):
        """El formulario incluye bio y avatar."""
        form = ProfileUpdateForm()
        self.assertIn('bio', form.fields)
        self.assertIn('avatar', form.fields)
