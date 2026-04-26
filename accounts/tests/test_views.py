"""Tests de integración para las vistas de la app accounts."""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User


class RegisterViewTest(TestCase):
    """Tests para la vista de registro de nuevos usuarios."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('register')
        self.valid_data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }

    def test_get_returns_200(self):
        """La página de registro responde con HTTP 200."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_get_uses_correct_template(self):
        """La página de registro usa el template correcto."""
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'accounts/register.html')

    def test_get_contains_form(self):
        """La página de registro contiene un formulario."""
        response = self.client.get(self.url)
        self.assertIn('form', response.context)

    def test_register_creates_user(self):
        """El registro crea el usuario en la base de datos."""
        self.client.post(self.url, self.valid_data)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_register_creates_profile(self):
        """El registro crea el perfil extendido del usuario."""
        self.client.post(self.url, self.valid_data)
        user = User.objects.get(username='newuser')
        self.assertTrue(hasattr(user, 'profile'))

    def test_register_redirects_to_home(self):
        """El registro exitoso redirige al dashboard."""
        response = self.client.post(self.url, self.valid_data)
        self.assertRedirects(response, reverse('home'))

    def test_register_logs_in_user(self):
        """El usuario queda autenticado tras el registro."""
        self.client.post(self.url, self.valid_data)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_register_with_duplicate_email_fails(self):
        """El registro con email duplicado no crea el usuario."""
        User.objects.create_user(username='existing', email='newuser@example.com', password='pass')
        response = self.client.post(self.url, self.valid_data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser').exists())

    def test_register_with_invalid_data_shows_form(self):
        """El registro con datos inválidos vuelve a mostrar el formulario."""
        data = {**self.valid_data, 'password2': 'diferente123!'}
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/register.html')

    def test_authenticated_user_redirected_from_register(self):
        """Un usuario ya autenticado es redirigido al intentar registrarse."""
        User.objects.create_user(username='existing', email='e@e.com', password='testpass123')
        self.client.login(username='existing', password='testpass123')
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('home'))


class LoginViewTest(TestCase):
    """Tests para la vista de inicio de sesión."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('login')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )

    def test_get_returns_200(self):
        """La página de login responde con HTTP 200."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_get_uses_correct_template(self):
        """La página de login usa el template correcto."""
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'accounts/login.html')

    def test_login_with_valid_credentials_redirects(self):
        """El login con credenciales válidas redirige al home."""
        response = self.client.post(self.url, {
            'username': 'testuser',
            'password': 'testpass123',
        })
        self.assertRedirects(response, reverse('home'))

    def test_login_authenticates_user(self):
        """El usuario queda autenticado tras el login exitoso."""
        self.client.post(self.url, {'username': 'testuser', 'password': 'testpass123'})
        response = self.client.get(reverse('home'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_with_wrong_password_fails(self):
        """El login con contraseña incorrecta no autentica al usuario."""
        response = self.client.post(self.url, {
            'username': 'testuser',
            'password': 'wrongpassword',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_with_nonexistent_user_fails(self):
        """El login con usuario inexistente no autentica."""
        response = self.client.post(self.url, {
            'username': 'noexiste',
            'password': 'cualquier',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class LogoutViewTest(TestCase):
    """Tests para la vista de cierre de sesión."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )

    def test_logout_redirects_to_login(self):
        """El logout redirige a la página de login."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('login'))

    def test_logout_ends_session(self):
        """Tras el logout el usuario ya no está autenticado."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(reverse('logout'))
        response = self.client.get(reverse('home'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class ProfileViewTest(TestCase):
    """Tests para la vista de perfil de usuario."""

    def setUp(self):
        self.client = Client()
        self.url = reverse('profile')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )

    def test_profile_requires_login(self):
        """El perfil requiere autenticación; redirige al login."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_get_returns_200(self):
        """La página de perfil responde con HTTP 200 para usuario autenticado."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_get_uses_correct_template(self):
        """La página de perfil usa el template correcto."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'accounts/profile.html')

    def test_get_contains_forms(self):
        """La página de perfil contiene los formularios de usuario y perfil."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertIn('user_form', response.context)
        self.assertIn('profile_form', response.context)

    def test_post_updates_user_data(self):
        """El POST actualiza los datos del usuario correctamente."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, {
            'first_name': 'Juan',
            'last_name': 'Pérez',
            'email': 'test@example.com',
            'bio': '',
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Juan')
        self.assertEqual(self.user.last_name, 'Pérez')

    def test_post_updates_profile_bio(self):
        """El POST actualiza la bio del perfil correctamente."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, {
            'first_name': '',
            'last_name': '',
            'email': 'test@example.com',
            'bio': 'Mi nueva biografía de prueba.',
        })
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.bio, 'Mi nueva biografía de prueba.')

    def test_post_valid_redirects_to_profile(self):
        """El POST exitoso redirige de vuelta al perfil."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(self.url, {
            'first_name': '',
            'last_name': '',
            'email': 'test@example.com',
            'bio': '',
        })
        self.assertRedirects(response, self.url)


class PasswordChangeViewTest(TestCase):
    """Tests para la vista de cambio de contraseña."""

    def setUp(self):
        self.url = reverse('change_password')
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
        )

    def test_requires_login(self):
        """El cambio de contraseña requiere autenticación."""
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_get_returns_200(self):
        """La página de cambio de contraseña responde con HTTP 200."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_get_uses_correct_template(self):
        """La página usa el template correcto."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'accounts/change_password.html')

    def test_change_password_valid(self):
        """El cambio de contraseña con datos válidos actualiza la contraseña."""
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, {
            'old_password': 'testpass123',
            'new_password1': 'NewSecurePass456!',
            'new_password2': 'NewSecurePass456!',
        })
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewSecurePass456!'))

    def test_change_password_redirects_to_profile(self):
        """El cambio exitoso de contraseña redirige al perfil."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(self.url, {
            'old_password': 'testpass123',
            'new_password1': 'NewSecurePass456!',
            'new_password2': 'NewSecurePass456!',
        })
        self.assertRedirects(response, reverse('profile'))

    def test_change_password_wrong_old_password_fails(self):
        """El cambio de contraseña falla si la contraseña actual es incorrecta."""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(self.url, {
            'old_password': 'incorrecta123',
            'new_password1': 'NewSecurePass456!',
            'new_password2': 'NewSecurePass456!',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('testpass123'))
